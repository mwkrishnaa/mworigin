import { useState } from 'react'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api, queryString } from '../../lib/api'
import { formatINR } from '../../lib/format'
import type { AdCampaignRecord, AdPlacementRecord } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function AdminAds() {
  const [status, setStatus] = useState('pending_review')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [funding, setFunding] = useState<Record<string, { amount: string; reference: string }>>({})
  const campaigns = useApi<AdCampaignRecord[]>(`/admin/ads/campaigns${queryString({ status })}`, [status])
  const placements = useApi<AdPlacementRecord[]>(`/admin/ads/placements`)

  function setFundingField(id: string, key: 'amount' | 'reference', value: string) {
    setFunding((current) => ({
      ...current,
      [id]: { amount: current[id]?.amount ?? '', reference: current[id]?.reference ?? '', [key]: value },
    }))
  }

  async function reviewCampaign(campaign: AdCampaignRecord, action: 'approve' | 'reject') {
    const note = action === 'reject' ? window.prompt('Rejection reason') ?? '' : 'Reviewed and approved'
    if (action === 'reject' && !note.trim()) return
    setBusy(campaign.id)
    setError('')
    try {
      await api.post(`/admin/ads/campaigns/${campaign.id}/review`, { action, note })
      await campaigns.reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not review campaign.')
    } finally {
      setBusy('')
    }
  }

  async function reviewCreative(campaign: AdCampaignRecord, creativeId: string, action: 'approve' | 'reject') {
    const note = action === 'reject' ? window.prompt('Rejection reason') ?? '' : 'Creative reviewed'
    if (action === 'reject' && !note.trim()) return
    setBusy(creativeId)
    setError('')
    try {
      await api.post(`/admin/ads/creatives/${creativeId}/review`, { action, note })
      await campaigns.reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not review creative.')
    } finally {
      setBusy('')
    }
  }

  async function suspendCampaign(campaign: AdCampaignRecord) {
    const note = window.prompt('Suspension reason') ?? ''
    if (!note.trim()) return
    setBusy(campaign.id)
    setError('')
    try {
      await api.post(`/admin/ads/campaigns/${campaign.id}/suspend`, { action: 'reject', note })
      await campaigns.reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not suspend campaign.')
    } finally {
      setBusy('')
    }
  }

  async function recordFunding(campaign: AdCampaignRecord) {
    const value = funding[campaign.id]
    const amountPaise = Math.round(Number(value?.amount) * 100)
    if (!Number.isFinite(amountPaise) || amountPaise <= 0 || !value?.reference.trim()) {
      setError('Enter a positive reconciled payment amount and a payment reference.')
      return
    }
    setBusy(campaign.id)
    setError('')
    try {
      await api.post(`/admin/ads/campaigns/${campaign.id}/fund`, {
        amount_paise: amountPaise,
        payment_reference: value.reference.trim(),
      })
      setFunding((current) => ({ ...current, [campaign.id]: { amount: '', reference: '' } }))
      await campaigns.reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not reconcile funding.')
    } finally {
      setBusy('')
    }
  }

  async function updatePlacement(placement: AdPlacementRecord, patch: Partial<AdPlacementRecord>) {
    setBusy(placement.key)
    setError('')
    try {
      await api.patch(`/admin/ads/placements/${placement.key}`, {
        enabled: patch.enabled ?? placement.enabled,
        max_ads: patch.max_ads ?? placement.max_ads,
        organic_gap: patch.organic_gap ?? placement.organic_gap,
      })
      await placements.reload()
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update placement.')
    } finally {
      setBusy('')
    }
  }

  return (
    <>
      <div className="page-head">
        <div><h1>Sponsored ads</h1><p>Moderate first-party campaigns and reconcile funding before delivery.</p></div>
      </div>
      <ErrorNote message={error || campaigns.error || placements.error} />
      <section className="card mb-2">
        <h2>Placement controls</h2>
        {placements.loading ? <PageLoader /> : (
          <div className="stack">
            {(placements.data ?? []).map((placement) => (
              <div className="row-between" key={placement.key}>
                <div><strong>{placement.label}</strong><div className="small muted">{placement.key} · organic gap {placement.organic_gap}</div></div>
                <div className="row">
                  <label className="small"><input type="checkbox" checked={Boolean(placement.enabled)} disabled={busy === placement.key} onChange={(event) => void updatePlacement(placement, { enabled: event.target.checked })} /> Enabled</label>
                  <label className="small">Max ads
                    <select value={placement.max_ads} disabled={busy === placement.key} onChange={(event) => {
                      void updatePlacement(placement, { max_ads: Number(event.target.value) })
                    }}>
                      {Array.from({ length: 10 }, (_, index) => index + 1).map((count) => (
                        <option value={count} key={count}>{count}</option>
                      ))}
                    </select>
                  </label>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
      <section className="card">
        <h2>Campaign review and funding</h2>
        <div className="pill-row mb-2">
          {['pending_review', 'approved', 'active', 'paused', 'rejected', 'ended'].map((value) => (
            <button type="button" className={`pill ${status === value ? 'active' : ''}`} key={value} onClick={() => setStatus(value)}>{value.replace('_', ' ')}</button>
          ))}
        </div>
        {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
          <div className="stack">
            {campaigns.data.map((campaign) => (
              <article className="card" key={campaign.id}>
                <div className="row-between">
                  <div><strong>{campaign.title}</strong><div className="small muted">{campaign.advertiser_name} · {campaign.product_name || 'Business profile'}</div></div>
                  <StatusBadge status={campaign.status} />
                </div>
                <p className="small muted">
                  {campaign.objective} · {campaign.placements.join(', ')} · {campaign.billing_model.toUpperCase()} {formatINR(campaign.bid_paise)} · Budget {formatINR(campaign.budget_paise)}
                </p>
                <div className="small">Funded {formatINR(campaign.funded_paise)} · Spend {formatINR(campaign.spent_paise)}</div>
                {campaign.review_note ? <div className="small mt-1">Review note: {campaign.review_note}</div> : null}
                {campaign.creatives.map((creative) => (
                  <div className="row-between mt-1" key={creative.id}>
                    <div><strong>{creative.headline}</strong> · <StatusBadge status={creative.status} />{creative.review_note ? <div className="small muted">{creative.review_note}</div> : null}</div>
                    {creative.status === 'pending_review' ? (
                      <div className="row">
                        <button className="btn btn-primary btn-sm" disabled={busy === creative.id} onClick={() => void reviewCreative(campaign, creative.id, 'approve')}>Approve creative</button>
                        <button className="btn btn-ghost btn-sm" disabled={busy === creative.id} onClick={() => void reviewCreative(campaign, creative.id, 'reject')}>Reject</button>
                      </div>
                    ) : null}
                  </div>
                ))}
                {campaign.status === 'pending_review' ? (
                  <div className="row mt-1">
                    <button className="btn btn-primary btn-sm" disabled={busy === campaign.id} onClick={() => void reviewCampaign(campaign, 'approve')}>Approve campaign</button>
                    <button className="btn btn-ghost btn-sm" disabled={busy === campaign.id} onClick={() => void reviewCampaign(campaign, 'reject')}>Reject</button>
                  </div>
                ) : null}
                {['approved', 'active', 'paused'].includes(campaign.status) ? (
                  <div className="row mt-1">
                    <button className="btn btn-ghost btn-sm" disabled={busy === campaign.id} onClick={() => void suspendCampaign(campaign)}>Suspend campaign</button>
                  </div>
                ) : null}
                {campaign.status === 'approved' || campaign.status === 'paused' ? (
                  <div className="row mt-1">
                    <input aria-label="Funding amount in rupees" type="number" min="0.01" step="0.01" placeholder="Amount ₹" value={funding[campaign.id]?.amount ?? ''} onChange={(event) => setFundingField(campaign.id, 'amount', event.target.value)} />
                    <input aria-label="Payment reference" maxLength={160} placeholder="Reconciled payment reference" value={funding[campaign.id]?.reference ?? ''} onChange={(event) => setFundingField(campaign.id, 'reference', event.target.value)} />
                    <button className="btn btn-primary btn-sm" disabled={busy === campaign.id} onClick={() => void recordFunding(campaign)}>Record reconciled funding</button>
                  </div>
                ) : null}
              </article>
            ))}
          </div>
        ) : <EmptyState title={`No ${status.replace('_', ' ')} campaigns`} />}
      </section>
    </>
  )
}
