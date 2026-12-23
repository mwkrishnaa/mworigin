import { useMemo, useState } from 'react'
import { ErrorNote, EmptyState, PageLoader, StatusBadge } from '../../components/ui'
import { api, queryString } from '../../lib/api'
import { formatINR } from '../../lib/format'
import type {
  AdAnalyticsRecord,
  AdCampaignRecord,
  BrandAccount,
  Page,
  Product,
} from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { useLocation } from 'react-router-dom'

const initialForm = {
  title: '',
  product_id: '',
  objective: 'enquiries',
  placement: 'discover_sellers',
  billing_model: 'cpc',
  bid_rupees: '10',
  daily_budget_rupees: '500',
  budget_rupees: '3000',
  target_city: '',
  target_category: '',
  starts_at: '',
  ends_at: '',
  headline: '',
  body: '',
}

export default function AdvertiserAds() {
  const isBrand = useLocation().pathname.startsWith('/brand/')
  const accounts = useApi<BrandAccount[]>(isBrand ? '/brand/accounts' : null)
  const brandAccountId = accounts.data?.[0]?.id ?? ''
  const productPath = isBrand
    ? brandAccountId
      ? `/brand/products${queryString({ brand_account_id: brandAccountId, page_size: 100 })}`
      : null
    : '/seller/products?page_size=100'
  const products = useApi<Page<Product>>(productPath, [productPath])
  const campaignPath = isBrand
    ? brandAccountId
      ? `/ads/campaigns${queryString({ brand_account_id: brandAccountId })}`
      : null
    : '/ads/campaigns'
  const campaigns = useApi<AdCampaignRecord[]>(campaignPath, [campaignPath])
  const analyticsPath = isBrand
    ? brandAccountId
      ? `/ads/analytics${queryString({ brand_account_id: brandAccountId })}`
      : null
    : '/ads/analytics'
  const analytics = useApi<AdAnalyticsRecord>(analyticsPath, [analyticsPath])
  const [form, setForm] = useState(initialForm)
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const placementOptions = useMemo(
    () => form.product_id
      ? [['marketplace_home', 'Marketplace home'], ['discover_products', 'Product discovery']]
      : [['marketplace_home', 'Marketplace home'], ['discover_sellers', 'Supplier discovery']],
    [form.product_id],
  )

  function update<K extends keyof typeof initialForm>(key: K, value: string) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function createCampaign(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy('create')
    setError('')
    try {
      const campaign = await api.post<AdCampaignRecord>('/ads/campaigns', {
        ...(isBrand ? { brand_account_id: brandAccountId } : {}),
        product_id: form.product_id || null,
        title: form.title,
        objective: form.objective,
        placements: [form.placement],
        target_city: form.target_city,
        target_category: form.target_category,
        billing_model: form.billing_model,
        bid_paise: Math.round(Number(form.bid_rupees) * 100),
        daily_budget_paise: Math.round(Number(form.daily_budget_rupees) * 100),
        budget_paise: Math.round(Number(form.budget_rupees) * 100),
        starts_at: form.starts_at ? new Date(form.starts_at).toISOString() : null,
        ends_at: form.ends_at ? new Date(form.ends_at).toISOString() : null,
      })
      await api.post(`/ads/campaigns/${campaign.id}/creatives${queryString({ brand_account_id: isBrand ? brandAccountId : undefined })}`, {
        headline: form.headline,
        body: form.body,
        cta_label: 'View',
      })
      await api.post(`/ads/campaigns/${campaign.id}/submit${queryString({ brand_account_id: isBrand ? brandAccountId : undefined })}`)
      setForm(initialForm)
      await Promise.all([campaigns.reload(), analytics.reload()])
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not submit the advertising campaign.')
      await campaigns.reload()
    } finally {
      setBusy('')
    }
  }

  async function changeStatus(campaign: AdCampaignRecord, action: 'activate' | 'pause') {
    setBusy(campaign.id)
    setError('')
    try {
      await api.post(`/ads/campaigns/${campaign.id}/${action}${queryString({ brand_account_id: isBrand ? brandAccountId : undefined })}`)
      await Promise.all([campaigns.reload(), analytics.reload()])
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : `Could not ${action} campaign.`)
    } finally {
      setBusy('')
    }
  }

  async function endCampaign(campaign: AdCampaignRecord) {
    if (!window.confirm(`End "${campaign.title}"? It cannot be resumed.`)) return
    setBusy(campaign.id)
    setError('')
    try {
      await api.post(`/ads/campaigns/${campaign.id}/end${queryString({ brand_account_id: isBrand ? brandAccountId : undefined })}`)
      await Promise.all([campaigns.reload(), analytics.reload()])
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not end campaign.')
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="studio-page">
      <div className="page-head">
        <div>
          <div className="eyebrow">MinuteWay Sponsored Marketplace</div>
          <h1>Sponsored ads</h1>
          <p>Create paid placements for your active products or business profile.</p>
        </div>
      </div>

      <div className="grid-4 mb-2">
        <div className="card"><div className="small muted">Impressions</div><strong>{analytics.data?.impressions ?? 0}</strong></div>
        <div className="card"><div className="small muted">Viewable impressions</div><strong>{analytics.data?.viewable_impressions ?? 0}</strong></div>
        <div className="card"><div className="small muted">Clicks</div><strong>{analytics.data?.clicks ?? 0}</strong></div>
        <div className="card"><div className="small muted">CTR</div><strong>{analytics.data?.ctr_percent ?? 0}%</strong></div>
        <div className="card"><div className="small muted">Enquiries</div><strong>{analytics.data?.enquiries ?? 0}</strong></div>
        <div className="card"><div className="small muted">Supplier referrals</div><strong>{analytics.data?.referrals ?? 0}</strong></div>
        <div className="card"><div className="small muted">Supplier-reported orders</div><strong>{analytics.data?.supplier_reported_orders ?? 0}</strong></div>
        <div className="card"><div className="small muted">MinuteWay orders placed</div><strong>{analytics.data?.platform_recorded_orders ?? 0}</strong></div>
        <div className="card"><div className="small muted">Verified orders</div><strong>{analytics.data?.verified_orders ?? 0}</strong></div>
        <div className="card"><div className="small muted">Recorded spend</div><strong>{formatINR(analytics.data?.spend_paise ?? 0)}</strong></div>
      </div>

      <div className="alert alert-info mb-2">
        Campaigns need MinuteWay review and manually reconciled funding before they can run. No online payment is collected. Creator fees and affiliate commissions are separate from ad spend.
      </div>
      <ErrorNote message={error || accounts.error || products.error || campaigns.error || analytics.error} />

      <section className="card mb-2">
        <h2>Create a sponsored campaign</h2>
        {isBrand && accounts.loading ? <PageLoader /> : (
          <form className="stack" onSubmit={(event) => void createCampaign(event)}>
            <label className="field">Campaign name
              <input required minLength={3} maxLength={160} value={form.title} onChange={(event) => update('title', event.target.value)} />
            </label>
            <label className="field">Promoted product (leave blank to promote your seller profile)
              <select value={form.product_id} onChange={(event) => {
                update('product_id', event.target.value)
                update('placement', event.target.value ? 'discover_products' : 'discover_sellers')
              }}>
                <option value="">Business profile</option>
                {(products.data?.items ?? []).filter((product) => product.status === 'active').map((product) => (
                  <option value={product.id} key={product.id}>{product.name}</option>
                ))}
              </select>
            </label>
            <label className="field">Ad headline
              <input required minLength={3} maxLength={120} value={form.headline} onChange={(event) => update('headline', event.target.value)} />
            </label>
            <label className="field">Ad copy
              <textarea maxLength={500} value={form.body} onChange={(event) => update('body', event.target.value)} />
            </label>
            <div className="row">
              <label className="field">Placement
                <select value={form.placement} onChange={(event) => update('placement', event.target.value)}>
                  {placementOptions.map(([value, label]) => <option value={value} key={value}>{label}</option>)}
                </select>
              </label>
              <label className="field">Billing model
                <select value={form.billing_model} onChange={(event) => update('billing_model', event.target.value)}>
                  <option value="cpc">CPC — per click</option>
                  <option value="cpm">CPM — per 1,000 viewable impressions</option>
                </select>
              </label>
              <label className="field">Bid (₹)
                <input required type="number" min="0.01" step="0.01" value={form.bid_rupees} onChange={(event) => update('bid_rupees', event.target.value)} />
              </label>
            </div>
            <div className="row">
              <label className="field">Daily budget cap (₹)
                <input required type="number" min="1" step="1" value={form.daily_budget_rupees} onChange={(event) => update('daily_budget_rupees', event.target.value)} />
              </label>
              <label className="field">Total campaign cap (₹)
                <input required type="number" min="1" step="1" value={form.budget_rupees} onChange={(event) => update('budget_rupees', event.target.value)} />
              </label>
              <label className="field">Target city (optional)
                <input maxLength={100} value={form.target_city} onChange={(event) => update('target_city', event.target.value)} />
              </label>
              <label className="field">Target category slug (optional)
                <input maxLength={120} value={form.target_category} onChange={(event) => update('target_category', event.target.value)} />
              </label>
            </div>
            <div className="row">
              <label className="field">Start date and time (optional)
                <input type="datetime-local" value={form.starts_at} onChange={(event) => update('starts_at', event.target.value)} />
              </label>
              <label className="field">End date and time (optional)
                <input type="datetime-local" value={form.ends_at} onChange={(event) => update('ends_at', event.target.value)} />
              </label>
            </div>
            <button className="btn btn-primary" type="submit" disabled={busy === 'create' || products.loading}>
              {busy === 'create' ? 'Submitting…' : 'Submit for review'}
            </button>
            {!products.loading && !products.data?.items.some((product) => product.status === 'active') ? (
              <p className="small muted">You can still promote your connected seller profile. Product placements require an active product.</p>
            ) : null}
          </form>
        )}
      </section>

      <section className="card">
        <div className="row-between"><h2>Your campaigns</h2><button className="btn btn-ghost btn-sm" type="button" onClick={() => void campaigns.reload()}>Refresh</button></div>
        {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
          <div className="stack">
            {campaigns.data.map((campaign) => (
              <article className="card" key={campaign.id}>
                <div className="row-between">
                  <div><strong>{campaign.title}</strong><div className="small muted">{campaign.product_name || campaign.advertiser_name} · {campaign.placements.join(', ')}</div></div>
                  <StatusBadge status={campaign.status} />
                </div>
                <div className="small muted mt-1">
                  {campaign.billing_model.toUpperCase()} bid {formatINR(campaign.bid_paise)} · Spend {formatINR(campaign.spent_paise)} / {formatINR(campaign.budget_paise)} · Funded {formatINR(campaign.funded_paise)}
                </div>
                {campaign.review_note ? <div className="small mt-1">{campaign.review_note}</div> : null}
                {campaign.creatives.map((creative) => (
                  <div className="small muted mt-1" key={creative.id}>
                    Creative: {creative.headline} · <StatusBadge status={creative.status} />
                    {creative.review_note ? ` · ${creative.review_note}` : ''}
                  </div>
                ))}
                <div className="row mt-1">
                  {campaign.status === 'approved' || campaign.status === 'paused' ? (
                    <button className="btn btn-primary btn-sm" type="button" disabled={busy === campaign.id} onClick={() => void changeStatus(campaign, 'activate')}>Activate</button>
                  ) : null}
                  {campaign.status === 'active' ? (
                    <button className="btn btn-ghost btn-sm" type="button" disabled={busy === campaign.id} onClick={() => void changeStatus(campaign, 'pause')}>Pause</button>
                  ) : null}
                  {['approved', 'active', 'paused'].includes(campaign.status) ? (
                    <button className="btn btn-ghost btn-sm" type="button" disabled={busy === campaign.id} onClick={() => void endCampaign(campaign)}>End campaign</button>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        ) : <EmptyState title="No sponsored campaigns yet" />}
      </section>
    </div>
  )
}
