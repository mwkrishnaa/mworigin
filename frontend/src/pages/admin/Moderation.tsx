import { useState } from 'react'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api } from '../../lib/api'
import { formatINR } from '../../lib/format'
import type { CreatorSocialPost, Page } from '../../lib/types'
import { useApi } from '../../lib/useApi'

interface ModerationProduct {
  id: string
  name: string
  status: string
  price_paise: number
  seller_id: string
  business_name: string
  city: string
  created_at: string
  open_reports: number
  is_sponsored: boolean
}

interface CreatorReviewItem {
  id: string
  post_id: string
  creator_name: string
  media_url: string
  status: string
  details?: string
  message?: string
  body?: string
  reason?: string
  created_at: string
}

export default function AdminModeration() {
  const [status, setStatus] = useState('under_review')
  const { data, loading, error, reload } = useApi<Page<ModerationProduct>>(`/admin/products?status=${status}`, [status])
  const creatorPosts = useApi<CreatorSocialPost[]>('/admin/creator-posts')
  const creatorComments = useApi<CreatorReviewItem[]>('/admin/creator-comments')
  const creatorReports = useApi<CreatorReviewItem[]>('/admin/creator-reports')
  const creatorAppeals = useApi<CreatorReviewItem[]>('/admin/creator-appeals')
  const [actionError, setActionError] = useState('')
  const [busy, setBusy] = useState('')

  async function sponsor(product: ModerationProduct) {
    setBusy(product.id)
    setActionError('')
    try {
      await api.post(`/admin/products/${product.id}/sponsor`, { is_sponsored: !product.is_sponsored })
      await reload()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not update sponsorship')
    } finally {
      setBusy('')
    }
  }

  async function moderate(product: ModerationProduct, action: 'approve' | 'reject') {
    const reason = action === 'reject' ? prompt('Rejection reason') ?? '' : 'Reviewed and approved'
    if (action === 'reject' && !reason) return
    setBusy(product.id)
    setActionError('')
    try {
      await api.post(`/admin/products/${product.id}/moderate`, { action, reason })
      await reload()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not moderate listing')
    } finally {
      setBusy('')
    }
  }

  async function moderateCreatorPost(post: CreatorSocialPost, action: 'approve' | 'reject') {
    const note = action === 'reject' ? prompt('Rejection reason') ?? '' : 'Reviewed and approved'
    if (action === 'reject' && !note.trim()) return
    setBusy(post.id)
    setActionError('')
    try {
      await api.post(`/admin/creator-posts/${post.id}/review`, { action, note })
      await creatorPosts.reload()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not review creator content')
    } finally {
      setBusy('')
    }
  }

  async function reviewCreatorItem(item: CreatorReviewItem, kind: 'report' | 'appeal', action: 'uphold' | 'dismiss' | 'restore') {
    const note = prompt('Add a moderation decision note') ?? ''
    if (note.trim().length < 3) return
    setBusy(item.id)
    setActionError('')
    try {
      await api.post(`/admin/creator-${kind === 'report' ? 'reports' : 'appeals'}/${item.id}/review`, { action, note })
      await Promise.all([creatorReports.reload(), creatorAppeals.reload(), creatorPosts.reload()])
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not review creator moderation item')
    } finally {
      setBusy('')
    }
  }

  async function moderateCreatorComment(item: CreatorReviewItem, action: 'approve' | 'reject') {
    const note = action === 'reject' ? prompt('Rejection reason') ?? '' : 'Reviewed and approved'
    if (action === 'reject' && !note.trim()) return
    setBusy(item.id)
    setActionError('')
    try {
      await api.post(`/admin/creator-comments/${item.id}/review`, { action, note })
      await creatorComments.reload()
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Could not review creator comment')
    } finally {
      setBusy('')
    }
  }

  return (
    <>
      <div className="page-head"><div><h1>Listing moderation</h1><p>Three open reports move a listing under review automatically.</p></div></div>
      <section className="card mb-2">
        <h2>Creator content review</h2>
        <p className="small muted">Creator posts, Reels and Stories are hidden from discovery until approved.</p>
        <ErrorNote message={creatorPosts.error} />
        {creatorPosts.loading ? <PageLoader /> : creatorPosts.data?.length ? (
          <div className="stack">
            {creatorPosts.data.map((post) => (
              <article className="card" key={post.id}>
                <div className="row-between"><strong>{post.creator_name} · {post.content_type}</strong><StatusBadge status={post.status} /></div>
                <p>{post.caption || 'No caption'}</p>
                <a href={post.media_url} target="_blank" rel="noreferrer">Review submitted media</a>
                <div className="row mt-1">
                  <button className="btn btn-primary btn-sm" disabled={busy === post.id} onClick={() => void moderateCreatorPost(post, 'approve')}>Approve</button>
                  <button className="btn btn-ghost btn-sm" disabled={busy === post.id} onClick={() => void moderateCreatorPost(post, 'reject')}>Reject</button>
                </div>
              </article>
            ))}
          </div>
        ) : <EmptyState title="No creator content awaiting review" />}
      </section>
      <section className="card mb-2">
        <h2>Creator comments</h2>
        <ErrorNote message={creatorComments.error} />
        {creatorComments.loading ? <PageLoader /> : creatorComments.data?.length ? <div className="stack">
          {creatorComments.data.map((item) => <article className="card" key={item.id}>
            <div className="row-between"><strong>{item.creator_name}'s post</strong><StatusBadge status={item.status} /></div>
            <p>{item.body}</p>
            <a href={item.media_url} target="_blank" rel="noreferrer">Review commented content</a>
            <div className="row mt-1">
              <button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void moderateCreatorComment(item, 'approve')}>Approve comment</button>
              <button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void moderateCreatorComment(item, 'reject')}>Reject comment</button>
            </div>
          </article>)}
        </div> : <EmptyState title="No creator comments awaiting review" />}
      </section>
      <section className="card mb-2">
        <h2>Creator content reports</h2>
        <ErrorNote message={creatorReports.error} />
        {creatorReports.loading ? <PageLoader /> : creatorReports.data?.length ? <div className="stack">
          {creatorReports.data.map((item) => <article className="card" key={item.id}>
            <div className="row-between"><strong>{item.creator_name} · {item.reason}</strong><StatusBadge status={item.status} /></div>
            <p>{item.details}</p><a href={item.media_url} target="_blank" rel="noreferrer">Reported content</a>
            <div className="row mt-1"><button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void reviewCreatorItem(item, 'report', 'uphold')}>Uphold report</button><button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void reviewCreatorItem(item, 'report', 'dismiss')}>Dismiss</button></div>
          </article>)}
        </div> : <EmptyState title="No open creator reports" />}
      </section>
      <section className="card mb-2">
        <h2>Creator moderation appeals</h2>
        <ErrorNote message={creatorAppeals.error} />
        {creatorAppeals.loading ? <PageLoader /> : creatorAppeals.data?.length ? <div className="stack">
          {creatorAppeals.data.map((item) => <article className="card" key={item.id}>
            <div className="row-between"><strong>{item.creator_name}</strong><StatusBadge status={item.status} /></div>
            <p>{item.message}</p><a href={item.media_url} target="_blank" rel="noreferrer">Appealed content</a>
            <div className="row mt-1"><button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void reviewCreatorItem(item, 'appeal', 'restore')}>Restore content</button><button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void reviewCreatorItem(item, 'appeal', 'uphold')}>Uphold rejection</button></div>
          </article>)}
        </div> : <EmptyState title="No pending creator appeals" />}
      </section>
      <div className="pill-row mb-2">
        {['under_review', 'active', 'archived'].map((value) => (
          <button key={value} className={`pill ${status === value ? 'active' : ''}`} onClick={() => setStatus(value)}>{value.replace('_', ' ')}</button>
        ))}
      </div>
      <ErrorNote message={error || actionError} />
      {loading ? <PageLoader /> : data && data.items.length > 0 ? (
        <div className="table-wrap">
          <table>
            <thead><tr><th>Listing</th><th>Seller</th><th>Price</th><th>Reports</th><th>Status</th><th></th></tr></thead>
            <tbody>
              {data.items.map((product) => (
                <tr key={product.id}>
                  <td>{product.name}{product.is_sponsored ? <span className="badge badge-amber" style={{ marginLeft: 8 }}>Featured</span> : null}<div className="small muted">{product.city}</div></td>
                  <td>{product.business_name}</td>
                  <td>{formatINR(product.price_paise)}</td>
                  <td>{product.open_reports > 0 ? <span className="badge badge-red">{product.open_reports}</span> : '0'}</td>
                  <td><StatusBadge status={product.status} /></td>
                  <td>
                    <div className="row">
                      <button className="btn btn-primary btn-sm" disabled={busy === product.id} onClick={() => void moderate(product, 'approve')}>Approve</button>
                      <button className="btn btn-ghost btn-sm" disabled={busy === product.id} onClick={() => void moderate(product, 'reject')}>Remove</button>
                      <button className="btn btn-ghost btn-sm" disabled={busy === product.id} onClick={() => void sponsor(product)}>{product.is_sponsored ? 'Remove feature' : 'Feature'}</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState title={`No ${status.replace('_', ' ')} listings`} />
      )}
    </>
  )
}
