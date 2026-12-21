import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api } from '../../lib/api'
import { formatINR } from '../../lib/format'
import type { BrandCampaign, CollaborationRecord, CreatorProfile, CreatorSocialPost } from '../../lib/types'
import { useApi } from '../../lib/useApi'

const blankProfile = {
  display_name: '',
  bio: '',
  category: '',
  location: '',
  portfolio_url: '',
}

type PlatformDraft = {
  platform: string
  url: string
  followers: string
  audience_location: string
  deliverable: string
  rate: string
  delivery_days: string
  revision_count: string
  usage_rights: string
  exclusivity: string
  add_ons: string
}

type RevisionDraft = {
  platform: string
  url: string
  evidence: string
}

const emptyPlatform: PlatformDraft = {
  platform: 'instagram',
  url: '',
  followers: '',
  audience_location: '',
  deliverable: 'Reel',
  rate: '',
  delivery_days: '7',
  revision_count: '1',
  usage_rights: '',
  exclusivity: '',
  add_ons: '',
}

export default function CreatorCollaboration() {
  const profile = useApi<CreatorProfile | null>('/creator/profile')
  const campaigns = useApi<BrandCampaign[]>(profile.data?.id ? '/creator/campaigns' : null, [profile.data?.id])
  const collaborations = useApi<CollaborationRecord[]>(profile.data?.id ? '/creator/collaborations' : null, [profile.data?.id])
  const posts = useApi<CreatorSocialPost[]>(profile.data?.id ? '/creator/posts' : null, [profile.data?.id])
  const [form, setForm] = useState(blankProfile)
  const [isDiscoverable, setIsDiscoverable] = useState(true)
  const [platforms, setPlatforms] = useState<PlatformDraft[]>([{ ...emptyPlatform }])
  const [postDraft, setPostDraft] = useState({ content_type: 'post', media_url: '', caption: '' })
  const [submission, setSubmission] = useState({ id: '', platform: 'instagram', url: '', evidence: '' })
  const [revisionDrafts, setRevisionDrafts] = useState<Record<string, RevisionDraft>>({})
  const [busy, setBusy] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!profile.data) return
    setForm({
      display_name: profile.data.display_name,
      bio: profile.data.bio,
      category: profile.data.category,
      location: profile.data.location,
      portfolio_url: profile.data.portfolio_url,
    })
    setIsDiscoverable(profile.data.is_discoverable)
    setPlatforms(profile.data.platforms.length ? profile.data.platforms.map((item) => ({
      platform: item.platform,
      url: item.url,
      followers: item.followers == null ? '' : String(item.followers),
      audience_location: item.audience_location,
      deliverable: item.rates[0]?.deliverable ?? 'Reel',
      rate: item.rates[0] ? String(item.rates[0].rate_paise / 100) : '',
      delivery_days: String((item.rates[0] as { delivery_days?: number } | undefined)?.delivery_days ?? 7),
      revision_count: String((item.rates[0] as { revision_count?: number } | undefined)?.revision_count ?? 1),
      usage_rights: (item.rates[0] as { usage_rights?: string } | undefined)?.usage_rights ?? '',
      exclusivity: (item.rates[0] as { exclusivity?: string } | undefined)?.exclusivity ?? '',
      add_ons: ((item.rates[0] as { add_ons?: string[] } | undefined)?.add_ons ?? []).join(', '),
    })) : [{ ...emptyPlatform }])
  }, [profile.data])

  async function runAction(key: string, action: () => Promise<unknown>) {
    setBusy(key)
    setErrorMessage('')
    setMessage('')
    try {
      await action()
      setMessage('Updated successfully.')
      await Promise.all([campaigns.reload(), collaborations.reload(), posts.reload()])
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'The action could not be completed.')
    } finally {
      setBusy('')
    }
  }

  async function saveProfile(event: React.FormEvent) {
    event.preventDefault()
    await runAction('profile', async () => {
      await api.put('/creator/profile', {
        display_name: form.display_name,
        bio: form.bio,
        category: form.category,
        location: form.location,
        portfolio_url: form.portfolio_url,
        is_discoverable: isDiscoverable,
        platforms: platforms.filter((item) => item.url.trim()).map((item) => ({
          platform: item.platform,
          url: item.url,
          followers: item.followers === '' ? null : Number(item.followers),
          audience_location: item.audience_location,
          rates: item.rate === '' ? [] : [{
            deliverable: item.deliverable,
            rate_paise: Math.round(Number(item.rate) * 100),
            delivery_days: Number(item.delivery_days || 7),
            revision_count: Number(item.revision_count || 1),
            usage_rights: item.usage_rights,
            exclusivity: item.exclusivity,
            add_ons: item.add_ons.split(',').map((value) => value.trim()).filter(Boolean),
          }],
        })),
      })
      await profile.reload()
    })
  }

  function respond(id: string, action: 'accept' | 'reject') {
    return runAction(id, () => api.post(`/creator/collaborations/${id}/respond`, { action, message: '' }))
  }

  function respondToAgreement(id: string, action: 'accept' | 'reject') {
    return runAction(id, () => api.post(`/creator/collaborations/${id}/agreement`, { action, message: '' }))
  }

  async function submitDeliverable(event: React.FormEvent) {
    event.preventDefault()
    const { id, platform, url, evidence } = submission
    await runAction(id, async () => {
      await api.post(`/creator/collaborations/${id}/deliverables`, {
        platform, content_url: url, evidence_note: evidence,
      })
      setSubmission({ id: '', platform: 'instagram', url: '', evidence: '' })
    })
  }

  async function resubmitDeliverable(
    event: React.FormEvent,
    collaborationId: string,
    deliverable: CollaborationRecord['deliverables'][number],
  ) {
    event.preventDefault()
    const draft = revisionDrafts[deliverable.id] ?? {
      platform: deliverable.platform,
      url: deliverable.content_url,
      evidence: deliverable.evidence_note,
    }
    await runAction(deliverable.id, async () => {
      await api.post(`/creator/collaborations/${collaborationId}/deliverables`, {
        platform: draft.platform,
        content_url: draft.url,
        evidence_note: draft.evidence,
        revision_of_id: deliverable.id,
      })
      setRevisionDrafts((current) => {
        const next = { ...current }
        delete next[deliverable.id]
        return next
      })
    })
  }

  function updateRevisionDraft(
    deliverable: CollaborationRecord['deliverables'][number],
    update: Partial<RevisionDraft>,
  ) {
    setRevisionDrafts((current) => {
      const existing = current[deliverable.id]
      return {
        ...current,
        [deliverable.id]: {
          platform: update.platform ?? existing?.platform ?? deliverable.platform,
          url: update.url ?? existing?.url ?? deliverable.content_url,
          evidence: update.evidence ?? existing?.evidence ?? deliverable.evidence_note,
        },
      }
    })
  }

  async function submitPost(event: React.FormEvent) {
    event.preventDefault()
    await runAction('post', async () => {
      await api.post('/creator/posts', postDraft)
      setPostDraft({ content_type: 'post', media_url: '', caption: '' })
    })
  }

  async function archivePost(post: CreatorSocialPost) {
    await runAction(post.id, () => api.del(`/creator/posts/${post.id}`))
  }

  if (profile.loading) return <div className="container section"><PageLoader /></div>

  return (
    <div className="container section">
      <div className="breadcrumbs"><Link to="/">MinuteWay</Link> / Creator workspace</div>
      <div className="page-head">
        <div><h1>Creator workspace</h1><p>Manage your profile, social content and brand partnerships.</p></div>
      </div>
      <ErrorNote message={errorMessage || profile.error || campaigns.error || collaborations.error || posts.error} />
      {message ? <div className="alert alert-info mb-2">{message}</div> : null}
      <div className="card mb-2">
        <h2>{profile.data ? 'Your creator profile' : 'Create a creator profile'}</h2>
        <p className="small muted">Follower counts are self-reported until an official provider verifies them. Public profile links are not account connections; OAuth is not configured.</p>
        <form className="stack" onSubmit={(event) => void saveProfile(event)}>
          <div className="grid-2">
            <label className="field">Display name<input required minLength={2} maxLength={120} value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} /></label>
            <label className="field">Category / niche<input required minLength={2} maxLength={120} value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} /></label>
            <label className="field">City<input maxLength={100} value={form.location} onChange={(event) => setForm({ ...form, location: event.target.value })} /></label>
            <label className="field">Portfolio URL (HTTPS)<input type="url" value={form.portfolio_url} onChange={(event) => setForm({ ...form, portfolio_url: event.target.value })} /></label>
            <label className="field">Bio<textarea maxLength={3000} value={form.bio} onChange={(event) => setForm({ ...form, bio: event.target.value })} /></label>
          </div>
          <label className="row small"><input type="checkbox" checked={isDiscoverable} onChange={(event) => setIsDiscoverable(event.target.checked)} /> Allow my profile and approved posts to appear in creator discovery</label>
          <div className="stack">
            <h3>Public social profile links and rate cards</h3>
            {platforms.map((item, index) => (
              <div className="card" key={index}>
                <div className="grid-2">
                  <label className="field">Platform<select value={item.platform} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, platform: event.target.value } : row))}>{['instagram', 'youtube', 'tiktok', 'facebook', 'other'].map((value) => <option key={value}>{value}</option>)}</select></label>
                  <label className="field">Public profile URL<input type="url" value={item.url} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, url: event.target.value } : row))} /></label>
                  <label className="field">Followers (self-reported)<input type="number" min="0" value={item.followers} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, followers: event.target.value } : row))} /></label>
                  <label className="field">Audience location<input maxLength={100} value={item.audience_location} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, audience_location: event.target.value } : row))} /></label>
                  <label className="field">Rate card deliverable<input maxLength={80} value={item.deliverable} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, deliverable: event.target.value } : row))} /></label>
                  <label className="field">Rate (₹)<input type="number" min="0" step="0.01" value={item.rate} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, rate: event.target.value } : row))} /></label>
                  <label className="field">Delivery time (days)<input type="number" min="1" max="365" value={item.delivery_days} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, delivery_days: event.target.value } : row))} /></label>
                  <label className="field">Revision count<input type="number" min="0" max="20" value={item.revision_count} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, revision_count: event.target.value } : row))} /></label>
                  <label className="field">Usage rights<input maxLength={300} placeholder="Organic posts, 30-day usage" value={item.usage_rights} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, usage_rights: event.target.value } : row))} /></label>
                  <label className="field">Exclusivity<input maxLength={300} placeholder="No competing category posts" value={item.exclusivity} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, exclusivity: event.target.value } : row))} /></label>
                  <label className="field">Optional add-ons<input placeholder="Extra revision, raw footage" value={item.add_ons} onChange={(event) => setPlatforms(platforms.map((row, i) => i === index ? { ...row, add_ons: event.target.value } : row))} /></label>
                </div>
                {platforms.length > 1 ? <button type="button" className="btn btn-ghost btn-sm" onClick={() => setPlatforms(platforms.filter((_, i) => i !== index))}>Remove platform</button> : null}
              </div>
            ))}
            {platforms.length < 10 ? <button type="button" className="btn btn-ghost btn-sm" onClick={() => setPlatforms([...platforms, { ...emptyPlatform }])}>Add a platform</button> : null}
          </div>
          <button className="btn btn-primary" disabled={busy === 'profile'}>Save creator profile</button>
        </form>
      </div>

      {profile.data ? <>
        <div className="card mb-2">
          <h2>Posts, Reels and Stories</h2>
          <p className="small muted">Link submissions stay private until admin review. A Story's 24-hour public window starts after approval. Upload native media from the Creator home feed; MinuteWay does not scrape social platforms.</p>
          <form className="stack" onSubmit={(event) => void submitPost(event)}>
            <label className="field">Content type
              <select value={postDraft.content_type} onChange={(event) => setPostDraft({ ...postDraft, content_type: event.target.value })}>
                <option value="post">Post</option><option value="reel">Reel</option><option value="story">Story</option>
              </select>
            </label>
            <label className="field">Media URL (HTTPS)
              <input required type="url" value={postDraft.media_url} onChange={(event) => setPostDraft({ ...postDraft, media_url: event.target.value })} />
            </label>
            <label className="field">Caption
              <textarea maxLength={3000} value={postDraft.caption} onChange={(event) => setPostDraft({ ...postDraft, caption: event.target.value })} />
            </label>
            <button className="btn btn-primary" disabled={busy === 'post'}>Submit for moderation</button>
          </form>
          <div className="stack mt-2">
            {posts.loading ? <PageLoader /> : posts.data?.length ? posts.data.map((post) => (
              <div className="card" key={post.id}>
                <div className="row-between"><strong>{post.content_type.toUpperCase()}</strong><StatusBadge status={post.status} /></div>
                <p className="small">{post.caption || 'No caption'}</p>
                <a href={post.media_url} target="_blank" rel="noreferrer">Open submitted media link</a>
                {post.moderation_note ? <p className="small muted">{post.moderation_note}</p> : null}
                {post.expires_at ? <p className="small muted">Story expires {new Date(post.expires_at).toLocaleString()}</p> : null}
                <button className="btn btn-ghost btn-sm mt-1" disabled={busy === post.id} onClick={() => void archivePost(post)}>Archive</button>
              </div>
            )) : <EmptyState title="No creator content yet" />}
          </div>
        </div>

        <div className="card mb-2">
          <h2>Social account connections</h2>
          <p className="small muted">No social account is connected. Official OAuth, permissions, token storage and provider review must be configured before this status can change. Your profile URLs above are public links only.</p>
          <div className="badge badge-gray">Not connected</div>
        </div>

        <div className="card mb-2">
          <h2>Campaign opportunities</h2>
          {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
            <div className="stack">{campaigns.data.map((campaign) => (
              <div className="card" key={campaign.id}>
                <div className="row-between"><strong>{campaign.title}</strong><span className="small muted">{campaign.business_name}</span></div>
                <p className="small">{campaign.brief}</p>
                <div className="small muted">{campaign.product_name || 'Business promotion'} · {campaign.target_city || 'All cities'} · {campaign.target_category || 'All categories'}</div>
                <button className="btn btn-primary btn-sm mt-1" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(`/creator/campaigns/${campaign.id}/apply`, { message: '' }))}>Apply</button>
              </div>
            ))}</div>
          ) : <EmptyState title="No open campaigns match right now" />}
        </div>

        <div className="card">
          <h2>Your invitations and collaborations</h2>
          {collaborations.loading ? <PageLoader /> : collaborations.data?.length ? (
            <div className="stack">{collaborations.data.map((row) => (
              <div className="card" key={row.id}>
                <div className="row-between"><div><strong>{row.campaign_title}</strong><div className="small muted">{row.business_name} · {row.request_type}</div></div><StatusBadge status={row.status} /></div>
                {row.message ? <p className="small">{row.message}</p> : null}
                <div className="small muted">Agreed fee: {row.agreed_amount_paise === null ? 'not set' : formatINR(row.agreed_amount_paise)} · Payment status: {row.payment_status}{row.due_at ? ` · Due ${new Date(row.due_at).toLocaleDateString()}` : ''}</div>
                {['invited', 'negotiating'].includes(row.status) ? <div className="row mt-1">
                  <button className="btn btn-primary btn-sm" disabled={busy === row.id} onClick={() => void respond(row.id, 'accept')}>Accept</button>
                  <button className="btn btn-ghost btn-sm" disabled={busy === row.id} onClick={() => void respond(row.id, 'reject')}>Decline</button>
                </div> : null}
                {row.status === 'agreement_pending' ? <div className="row mt-1">
                  <span className="small">Review the agreed deliverable and fee above before confirming.</span>
                  <button className="btn btn-primary btn-sm" disabled={busy === row.id} onClick={() => void respondToAgreement(row.id, 'accept')}>Confirm agreement</button>
                  <button className="btn btn-ghost btn-sm" disabled={busy === row.id} onClick={() => void respondToAgreement(row.id, 'reject')}>Decline agreement</button>
                </div> : null}
                {row.status === 'active' ? (
                  <form className="row mt-1" onSubmit={(event) => void submitDeliverable(event)}>
                    <input type="hidden" value={submission.id} />
                    <select aria-label="Collaboration" value={submission.id} onChange={(event) => setSubmission({ ...submission, id: event.target.value })}>
                      <option value="">Choose collaboration</option><option value={row.id}>{row.campaign_title}</option>
                    </select>
                    <select aria-label="Platform" value={submission.platform} onChange={(event) => setSubmission({ ...submission, platform: event.target.value })}>{['instagram', 'youtube', 'tiktok', 'facebook', 'other'].map((value) => <option key={value}>{value}</option>)}</select>
                    <input required type="url" placeholder="Public post URL (HTTPS)" value={submission.id === row.id ? submission.url : ''} onFocus={() => setSubmission({ ...submission, id: row.id })} onChange={(event) => setSubmission({ id: row.id, platform: submission.platform, url: event.target.value, evidence: submission.evidence })} />
                    <input placeholder="Evidence note (optional)" value={submission.id === row.id ? submission.evidence : ''} onFocus={() => setSubmission({ ...submission, id: row.id })} onChange={(event) => setSubmission({ id: row.id, platform: submission.platform, url: submission.url, evidence: event.target.value })} />
                    <button className="btn btn-primary btn-sm" disabled={busy === row.id || submission.id !== row.id}>Submit content</button>
                  </form>
                ) : null}
                {row.deliverables.map((item) => (
                  <div className="card mt-1" key={item.id}>
                    <div className="small">
                      <a href={item.content_url} target="_blank" rel="noreferrer">{item.platform} submission</a>
                      {' · '}<StatusBadge status={item.status} />
                    </div>
                    {item.review_note ? <p className="small muted">{item.review_note}</p> : null}
                    {item.status === 'revision_requested' ? (
                      <form className="stack mt-1" onSubmit={(event) => void resubmitDeliverable(event, row.id, item)}>
                        <label className="field">Updated public content URL
                          <input
                            required
                            type="url"
                            value={(revisionDrafts[item.id] ?? { url: item.content_url }).url}
                            onChange={(event) => updateRevisionDraft(item, { url: event.target.value })}
                          />
                        </label>
                        <label className="field">Evidence note
                          <textarea
                            maxLength={3000}
                            value={(revisionDrafts[item.id] ?? { evidence: item.evidence_note }).evidence}
                            onChange={(event) => updateRevisionDraft(item, { evidence: event.target.value })}
                          />
                        </label>
                        <button className="btn btn-primary btn-sm" disabled={busy === item.id}>Resubmit for review</button>
                      </form>
                    ) : null}
                  </div>
                ))}
              </div>
            ))}</div>
          ) : <EmptyState title="No invitations or collaborations yet" />}
        </div>
      </> : null}
    </div>
  )
}
