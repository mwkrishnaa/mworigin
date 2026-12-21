import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api, queryString } from '../../lib/api'
import { formatINR } from '../../lib/format'
import type { BrandAccount, BrandCampaign, CollaborationRecord, CreatorProfile, Page, Product } from '../../lib/types'
import { useApi } from '../../lib/useApi'
import { useAuth } from '../../lib/auth'

const initialForm = {
  title: '',
  brief: '',
  product_id: '',
  website_id: '',
  objective: 'brand_awareness',
  placements: ['discover', 'creator_content'],
  creator_required: true,
  target_city: '',
  target_category: '',
  target_interests_text: '',
  target_state: '',
  target_country: 'India',
  target_languages_text: '',
  target_age_groups_text: '',
  deliverables_text: '',
  budget_paise: '',
  creator_budget_paise: '',
  affiliate_budget_paise: '',
  starts_at: '',
  ends_at: '',
}

function localDateTime(value: string | null) {
  if (!value) return ''
  const date = new Date(value)
  const part = (number: number) => String(number).padStart(2, '0')
  return `${date.getFullYear()}-${part(date.getMonth() + 1)}-${part(date.getDate())}T${part(date.getHours())}:${part(date.getMinutes())}`
}

export default function BrandCollaboration() {
  const { seller } = useAuth()
  const [brandAccountId, setBrandAccountId] = useState('')
  const [form, setForm] = useState(initialForm)
  const [search, setSearch] = useState({
    q: '', category: '', location: '', state: '', country: 'India', language: '',
    audience_location: '', availability: '', platform: '', content_type: '',
    min_followers: '', max_followers: '', max_rate: '',
  })
  const [filters, setFilters] = useState(search)
  const [busy, setBusy] = useState('')
  const [editingCampaignId, setEditingCampaignId] = useState('')
  const [campaignStep, setCampaignStep] = useState(1)
  const [message, setMessage] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const selectedBrandId = brandAccountId || accounts.data?.[0]?.id || ''
  const brandQuery = queryString({ brand_account_id: selectedBrandId })
  const campaigns = useApi<BrandCampaign[]>(selectedBrandId ? `/brand/campaigns${brandQuery}` : null, [brandQuery])
  const analytics = useApi<{
    campaigns_total: number
    active_campaigns: number
    applications_total: number
    invitations_total: number
    active_collaborations: number
    completed_collaborations: number
    pending_deliverables: number
    approved_deliverables: number
  }>(selectedBrandId ? `/brand/analytics${brandQuery}` : null, [brandQuery])
  const collaborations = useApi<CollaborationRecord[]>(selectedBrandId ? `/brand/collaborations${brandQuery}` : null, [brandQuery])
  const shortlist = useApi<CreatorProfile[]>(selectedBrandId ? `/brand/creators/shortlist${brandQuery}` : null, [brandQuery])
  const products = useApi<Page<Product>>(selectedBrandId ? `/brand/products${brandQuery}` : null, [brandQuery])
  const stores = useApi<{ id: string; name: string; slug: string; status: string }[]>(selectedBrandId ? `/brand/stores${brandQuery}` : null, [brandQuery])
  const creatorPath = `/brand/creators${queryString({
    brand_account_id: selectedBrandId,
    q: filters.q,
    category: filters.category,
    location: filters.location,
    state: filters.state,
    country: filters.country,
    language: filters.language,
    audience_location: filters.audience_location,
    availability: filters.availability,
    min_followers: filters.min_followers || undefined,
    max_followers: filters.max_followers || undefined,
    platform: filters.platform,
    content_type: filters.content_type,
    max_rate_paise: filters.max_rate ? Math.round(Number(filters.max_rate) * 100) : undefined,
  })}`
  const creators = useApi<Page<CreatorProfile>>(selectedBrandId ? creatorPath : null, [creatorPath])
  const selectedAccount = accounts.data?.find((account) => account.id === selectedBrandId) ?? null
  const actionPath = (path: string) => `${path}${brandQuery}`

  async function runAction(key: string, action: () => Promise<unknown>) {
    setBusy(key)
    setErrorMessage('')
    setMessage('')
    try {
      await action()
      setMessage('Updated successfully.')
      await Promise.all([campaigns.reload(), collaborations.reload(), accounts.reload(), analytics.reload()])
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'The action could not be completed.')
    } finally {
      setBusy('')
    }
  }

  async function createCampaign(event: React.FormEvent) {
    event.preventDefault()
    await runAction('create', async () => {
      const payload = {
        ...form,
        brand_account_id: selectedBrandId,
        product_id: form.product_id || null,
        website_id: form.website_id || null,
        budget_paise: Math.round(Number(form.budget_paise || 0) * 100),
        creator_budget_paise: Math.round(Number(form.creator_budget_paise || 0) * 100),
        affiliate_budget_paise: Math.round(Number(form.affiliate_budget_paise || 0) * 100),
        target_interests: form.target_interests_text.split(',').map((item) => item.trim()).filter(Boolean).slice(0, 20),
        target_state: form.target_state,
        target_country: form.target_country,
        target_languages: form.target_languages_text.split(',').map((item) => item.trim()).filter(Boolean),
        target_age_groups: form.target_age_groups_text.split(',').map((item) => item.trim()).filter(Boolean),
        deliverables: form.deliverables_text.split(',').map((item) => item.trim()).filter(Boolean),
        starts_at: form.starts_at ? new Date(form.starts_at).toISOString() : null,
        ends_at: form.ends_at ? new Date(form.ends_at).toISOString() : null,
      }
      if (editingCampaignId) {
        await api.put(`/brand/campaigns/${editingCampaignId}${brandQuery}`, payload)
      } else {
        await api.post('/brand/campaigns', payload)
      }
      setForm(initialForm)
      setEditingCampaignId('')
    })
  }

  function editCampaign(campaign: BrandCampaign) {
    setEditingCampaignId(campaign.id)
    setForm({
      title: campaign.title,
      brief: campaign.brief,
      product_id: campaign.product_id ?? '',
      website_id: campaign.website_id ?? '',
      objective: campaign.objective,
      placements: campaign.placements,
      creator_required: campaign.creator_required ?? false,
      target_city: campaign.target_city,
      target_category: campaign.target_category,
      target_interests_text: (campaign.target_interests ?? []).join(', '),
      target_state: campaign.target_state ?? '',
      target_country: campaign.target_country ?? 'India',
      target_languages_text: (campaign.target_languages ?? []).join(', '),
      target_age_groups_text: (campaign.target_age_groups ?? []).join(', '),
      deliverables_text: (campaign.deliverables ?? []).join(', '),
      budget_paise: String(campaign.budget_paise / 100),
      creator_budget_paise: String((campaign.creator_budget_paise ?? 0) / 100),
      affiliate_budget_paise: String((campaign.affiliate_budget_paise ?? 0) / 100),
      starts_at: localDateTime(campaign.starts_at),
      ends_at: localDateTime(campaign.ends_at),
    })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  function invite(campaign: BrandCampaign, creator: CreatorProfile) {
    return runAction(`${campaign.id}:${creator.id}`, () =>
      api.post(actionPath(`/brand/campaigns/${campaign.id}/invite/${creator.id}`), {
        message: `We would like to invite you to "${campaign.title}".`,
      }),
    )
  }

  function toggleShortlist(creator: CreatorProfile) {
    const path = actionPath(`/brand/creators/${creator.id}/shortlist`)
    return runAction(`shortlist:${creator.id}`, async () => {
      if (creator.is_shortlisted) await api.del(path)
      else await api.post(path)
      await Promise.all([creators.reload(), shortlist.reload()])
    })
  }

  function respond(row: CollaborationRecord, action: 'accept' | 'reject') {
    return runAction(row.id, () =>
      api.post(actionPath(`/brand/collaborations/${row.id}/respond`), { action, message: '' }),
    )
  }

  function saveAgreement(row: CollaborationRecord) {
    const raw = prompt('Agreed creator fee in INR', String((row.agreed_amount_paise ?? row.proposed_amount_paise ?? 0) / 100))
    if (raw === null) return
    const amount = Number(raw)
    if (!Number.isFinite(amount) || amount < 0) {
      setErrorMessage('Enter a valid non-negative INR amount.')
      return
    }
    const paymentStatus = prompt(
      'Manual payment status: pending, partially_paid, recorded_paid, cancelled',
      row.payment_status || 'pending',
    )
    if (paymentStatus === null) return
    if (!['pending', 'partially_paid', 'recorded_paid', 'cancelled'].includes(paymentStatus)) {
      setErrorMessage('Choose a supported payment status.')
      return
    }
    const paymentReference = prompt('External payment reference (optional)', row.payment_reference || '')
    if (paymentReference === null) return
    const deadline = prompt('Deliverable deadline (optional ISO date/time)', row.due_at || '')
    if (deadline === null) return
    const deadlineTime = deadline ? Date.parse(deadline) : null
    if (deadline && !Number.isFinite(deadlineTime)) {
      setErrorMessage('Enter a valid ISO date/time deadline.')
      return
    }
    const paymentNote = prompt('Manual payment note (optional)', row.payment_note || '')
    if (paymentNote === null) return
    return runAction(row.id, () =>
      api.patch(actionPath(`/brand/collaborations/${row.id}/agreement`), {
        agreed_amount_paise: Math.round(amount * 100),
        payment_status: paymentStatus,
        payment_reference: paymentReference,
        due_at: deadlineTime === null ? null : new Date(deadlineTime).toISOString(),
        payment_note: paymentNote,
      }),
    )
  }

  function reviewDeliverable(id: string, action: 'approve' | 'request_revision' | 'reject') {
    const note = action === 'approve' ? 'Approved for promotion' : prompt(
      action === 'request_revision' ? 'Requested changes' : 'Reason for rejection',
    ) ?? ''
    if (action !== 'approve' && !note.trim()) return
    return runAction(id, () => api.post(actionPath(`/brand/deliverables/${id}/review`), { action, note }))
  }

  function promote(id: string) {
    return runAction(id, () => api.post(actionPath(`/brand/deliverables/${id}/promote`), {}))
  }

  function completeCollaboration(row: CollaborationRecord) {
    return runAction(row.id, () => api.post(actionPath(`/brand/collaborations/${row.id}/complete`)))
  }

  function togglePlacement(value: string) {
    if (!form.placements.includes(value) && form.placements.length >= 4) {
      setErrorMessage('Choose up to four placements.')
      return
    }
    setForm((current) => ({
      ...current,
      placements: current.placements.includes(value)
        ? current.placements.filter((item) => item !== value)
        : [...current.placements, value],
    }))
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Brand marketing workspace</h1>
          <p>Plan campaigns, promote connected commerce records and collaborate with creators.</p>
        </div>
      </div>
      <ErrorNote message={errorMessage || accounts.error || campaigns.error || analytics.error || collaborations.error || creators.error || shortlist.error || products.error || stores.error} />
      {message ? <div className="alert alert-info mb-2">{message}</div> : null}
      {analytics.loading ? <PageLoader /> : analytics.data ? (
        <div className="card mb-2">
          <h2>Workspace activity</h2>
          <p className="small muted">Counts from saved campaigns and collaboration records. Impressions, reach, spend, and conversions are not currently measured.</p>
          <div className="grid-2">
            <div><strong>{analytics.data.campaigns_total}</strong><div className="small muted">Campaigns · {analytics.data.active_campaigns} active</div></div>
            <div><strong>{analytics.data.applications_total} / {analytics.data.invitations_total}</strong><div className="small muted">Creator applications / invitations</div></div>
            <div><strong>{analytics.data.active_collaborations} / {analytics.data.completed_collaborations}</strong><div className="small muted">Active / completed collaborations</div></div>
            <div><strong>{analytics.data.pending_deliverables} / {analytics.data.approved_deliverables}</strong><div className="small muted">Pending / approved deliverables</div></div>
          </div>
        </div>
      ) : null}

      {accounts.loading ? <PageLoader /> : accounts.data?.length ? (
        <div className="card mb-2">
          <div className="row-between">
            <div className="grow">
              <label className="field">Brand business
                <select value={selectedBrandId} onChange={(event) => setBrandAccountId(event.target.value)}>
                  {accounts.data.map((account) => <option key={account.id} value={account.id}>{account.name}{account.seller_id ? ' · Seller-connected' : ' · External brand'}</option>)}
                </select>
              </label>
            </div>
            {seller ? (
              <button className="btn btn-ghost btn-sm" disabled={busy === 'link-seller'} onClick={() => void runAction('link-seller', () => api.post('/brand/accounts/link-seller'))}>
                Connect Seller business
              </button>
            ) : null}
          </div>
          {selectedAccount ? (
            <div className="row-between">
              <div className="small muted">
                {selectedAccount.seller_id ? 'Using the same Seller business, store and products.' : 'External Brand profile; no Seller account is required.'}
                {selectedAccount.verification_status === 'verified' ? ' · Brand verified' : ` · Verification ${selectedAccount.verification_status}`}
              </div>
              <StatusBadge status={selectedAccount.verification_status} />
            </div>
          ) : null}
          {selectedAccount?.verification_status !== 'verified' ? (
            <div className="alert alert-info mt-1">
              Campaign creation and activation require Brand verification. {selectedAccount?.seller_id ? <Link to="/seller/verification">Complete Seller verification</Link> : 'Your business registration is awaiting admin review.'}
            </div>
          ) : null}
        </div>
      ) : (
        <div className="card mb-2">
          <h2>Start your Brand Platform workspace</h2>
          <p className="muted">Register a verified external brand, or connect an existing Seller business without duplicating products or stores.</p>
          <div className="row">
            <Link className="btn btn-primary" to="/brand/register">Register an external brand</Link>
            {seller ? <button className="btn btn-ghost" disabled={busy === 'link-seller'} onClick={() => void runAction('link-seller', () => api.post('/brand/accounts/link-seller'))}>Connect Seller business</button> : null}
          </div>
        </div>
      )}

      <div className="card mb-2">
        <h2>{editingCampaignId ? 'Edit campaign' : 'Create a campaign'}</h2>
        <p className="small muted">Campaign budget, creator compensation and affiliate commission are tracked separately. Campaigns require admin review; MinuteWay does not collect ad spend or creator payouts.</p>
        <div className="row mb-2" role="tablist" aria-label="Campaign builder steps">
          {['Campaign', 'Audience', 'Platforms', 'Deliverables', 'Creators', 'Budget', 'Review'].map((label, index) => (
            <button
              type="button"
              role="tab"
              aria-selected={campaignStep === index + 1}
              className={`btn btn-sm ${campaignStep === index + 1 ? 'btn-primary' : 'btn-ghost'}`}
              key={label}
              onClick={() => setCampaignStep(index + 1)}
            >
              {index + 1}. {label}
            </button>
          ))}
        </div>
        <form className="stack" onSubmit={(event) => void createCampaign(event)}>
          <div className="grid-2">
            <label className="field">Campaign title<input required minLength={3} maxLength={160} value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} /></label>
            {selectedAccount?.seller_id ? <label className="field">Existing store (optional)
              <select value={form.website_id} onChange={(event) => setForm({ ...form, website_id: event.target.value })}>
                <option value="">All business pages</option>
                {(stores.data ?? []).map((store) => <option key={store.id} value={store.id}>{store.name}</option>)}
              </select>
            </label> : null}
            <label className="field">Existing product (optional)
              <select value={form.product_id} onChange={(event) => setForm({ ...form, product_id: event.target.value })}>
                <option value="">Business page promotion</option>
                {(products.data?.items ?? []).map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}
              </select>
            </label>
          </div>
          <label className="field">Creator brief<textarea required minLength={10} maxLength={5000} value={form.brief} onChange={(event) => setForm({ ...form, brief: event.target.value })} /></label>
          <div className="grid-2">
            <label className="field">Objective<select value={form.objective} onChange={(event) => setForm({ ...form, objective: event.target.value })}>
              {['sales', 'store_visits', 'local_awareness', 'enquiries', 'brand_awareness', 'product_discovery', 'creator_promotion'].map((value) => <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>)}
            </select></label>
            <label className="field">Budget (₹)<input type="number" min="0" step="0.01" value={form.budget_paise} onChange={(event) => setForm({ ...form, budget_paise: event.target.value })} /></label>
            <label className="field">Creator compensation budget (₹)<input type="number" min="0" step="0.01" value={form.creator_budget_paise} onChange={(event) => setForm({ ...form, creator_budget_paise: event.target.value })} /></label>
            <label className="field">Affiliate commission budget (₹)<input type="number" min="0" step="0.01" value={form.affiliate_budget_paise} onChange={(event) => setForm({ ...form, affiliate_budget_paise: event.target.value })} /></label>
            <label className="field">Target city<input maxLength={100} value={form.target_city} onChange={(event) => setForm({ ...form, target_city: event.target.value })} /></label>
            <label className="field">Target state<input maxLength={100} value={form.target_state} onChange={(event) => setForm({ ...form, target_state: event.target.value })} /></label>
            <label className="field">Target country<input maxLength={100} value={form.target_country} onChange={(event) => setForm({ ...form, target_country: event.target.value })} /></label>
            <label className="field">Target category<input maxLength={120} value={form.target_category} onChange={(event) => setForm({ ...form, target_category: event.target.value })} /></label>
            <label className="field">Audience interests<input maxLength={1000} placeholder="Toys, family activities, handicrafts" value={form.target_interests_text} onChange={(event) => setForm({ ...form, target_interests_text: event.target.value })} /><span className="hint">Comma-separated interests; up to 20.</span></label>
            <label className="field">Languages<input placeholder="English, Telugu" value={form.target_languages_text} onChange={(event) => setForm({ ...form, target_languages_text: event.target.value })} /></label>
            <label className="field">Age groups<input placeholder="18-24, 25-34" value={form.target_age_groups_text} onChange={(event) => setForm({ ...form, target_age_groups_text: event.target.value })} /></label>
            <label className="field">Requested deliverables<input placeholder="Reel, Story, Feed post" value={form.deliverables_text} onChange={(event) => setForm({ ...form, deliverables_text: event.target.value })} /></label>
            <label className="field">Starts (optional)<input type="datetime-local" value={form.starts_at} onChange={(event) => setForm({ ...form, starts_at: event.target.value })} /></label>
            <label className="field">Ends (optional)<input type="datetime-local" value={form.ends_at} onChange={(event) => setForm({ ...form, ends_at: event.target.value })} /></label>
          </div>
          <div className="row">
            {['discover', 'offers', 'products', 'creator_content', 'business_page'].map((placement) => (
              <label className="small" key={placement}>
                <input type="checkbox" checked={form.placements.includes(placement)} onChange={() => togglePlacement(placement)} /> {placement.replaceAll('_', ' ')}
              </label>
            ))}
          </div>
          <label className="row small"><input type="checkbox" checked={form.creator_required} onChange={(event) => setForm({ ...form, creator_required: event.target.checked })} /> Creator collaboration required</label>
          <div className="card">
            <strong>Campaign preview</strong>
            <div className="small muted mt-1">
              {form.title || 'Campaign title'} · {form.objective.replaceAll('_', ' ')} · {form.product_id ? products.data?.items.find((item) => item.id === form.product_id)?.name : 'Business promotion'}
              {' · '}{form.target_city || 'All cities'} · {form.placements.join(', ') || 'No placements selected'}
            </div>
            <div className="small muted">Advertising budget {formatINR(Math.round(Number(form.budget_paise || 0) * 100))} · Creator {formatINR(Math.round(Number(form.creator_budget_paise || 0) * 100))} · Affiliate {formatINR(Math.round(Number(form.affiliate_budget_paise || 0) * 100))}</div>
          </div>
          <div className="row">
            <button className="btn btn-primary" disabled={busy === 'create' || form.placements.length === 0 || !selectedBrandId || selectedAccount?.verification_status !== 'verified' || selectedAccount.membership_role === 'analyst'}>{editingCampaignId ? 'Save changes and resubmit for review' : 'Submit for review'}</button>
            {editingCampaignId ? <button type="button" className="btn btn-ghost" onClick={() => { setEditingCampaignId(''); setForm(initialForm) }}>Cancel edit</button> : null}
          </div>
        </form>
      </div>

      <div className="card mb-2">
        <h2>Your campaigns</h2>
        {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
          <div className="stack">
            {campaigns.data.map((campaign) => (
              <div className="card" key={campaign.id}>
                <div className="row-between">
                  <div><strong>{campaign.title}</strong><div className="small muted">{campaign.product_name || 'Business page'} · {campaign.target_city || 'All cities'} · {campaign.application_count} creator requests</div></div>
                  <StatusBadge status={campaign.status} />
                </div>
                <div className="small mt-1">{campaign.brief}</div>
                <div className="row mt-1">
                  {['approved', 'paused'].includes(campaign.status) ? <button className="btn btn-primary btn-sm" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(actionPath(`/brand/campaigns/${campaign.id}/activate`)))}>{campaign.status === 'paused' ? 'Resume' : 'Activate'}</button> : null}
                  {campaign.status === 'active' ? <button className="btn btn-ghost btn-sm" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(actionPath(`/brand/campaigns/${campaign.id}/pause`)))}>Pause</button> : null}
                  {!['completed', 'cancelled'].includes(campaign.status) ? <button className="btn btn-ghost btn-sm" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(actionPath(`/brand/campaigns/${campaign.id}/cancel`)))}>Cancel</button> : null}
                  {campaign.status !== 'active' && campaign.status !== 'completed' ? <button className="btn btn-ghost btn-sm" onClick={() => editCampaign(campaign)}>Edit</button> : null}
                  <span className="small muted">Budget {formatINR(campaign.budget_paise)}</span>
                </div>
              </div>
            ))}
          </div>
        ) : <EmptyState title="No campaigns yet" />}
      </div>

      <div className="card mb-2">
        <h2>Discover creators</h2>
        <form className="row mb-2" onSubmit={(event) => { event.preventDefault(); setFilters(search) }}>
          <input placeholder="Name or username" value={search.q} onChange={(event) => setSearch({ ...search, q: event.target.value })} />
          <input placeholder="Category" value={search.category} onChange={(event) => setSearch({ ...search, category: event.target.value })} />
          <input placeholder="City" value={search.location} onChange={(event) => setSearch({ ...search, location: event.target.value })} />
          <input placeholder="State" value={search.state} onChange={(event) => setSearch({ ...search, state: event.target.value })} />
          <input placeholder="Country" value={search.country} onChange={(event) => setSearch({ ...search, country: event.target.value })} />
          <input placeholder="Language" value={search.language} onChange={(event) => setSearch({ ...search, language: event.target.value })} />
          <input placeholder="Audience location" value={search.audience_location} onChange={(event) => setSearch({ ...search, audience_location: event.target.value })} />
          <input type="number" min="0" placeholder="Minimum followers" value={search.min_followers} onChange={(event) => setSearch({ ...search, min_followers: event.target.value })} />
          <input type="number" min="0" placeholder="Maximum followers" value={search.max_followers} onChange={(event) => setSearch({ ...search, max_followers: event.target.value })} />
          <input type="number" min="0" step="0.01" placeholder="Max rate ₹" value={search.max_rate} onChange={(event) => setSearch({ ...search, max_rate: event.target.value })} />
          <select value={search.availability} onChange={(event) => setSearch({ ...search, availability: event.target.value })}>
            <option value="">Any availability</option><option value="available">Available</option><option value="limited">Limited</option><option value="unavailable">Unavailable</option>
          </select>
          <select value={search.platform} onChange={(event) => setSearch({ ...search, platform: event.target.value })}>
            <option value="">Any platform</option>{['instagram', 'youtube', 'tiktok', 'facebook'].map((item) => <option key={item}>{item}</option>)}
          </select>
          <select value={search.content_type} onChange={(event) => setSearch({ ...search, content_type: event.target.value })}>
            <option value="">Any content type</option>{['post', 'reel', 'story'].map((item) => <option key={item}>{item}</option>)}
          </select>
          <button className="btn btn-primary btn-sm">Search</button>
        </form>
        {creators.loading ? <PageLoader /> : creators.data?.items.length ? (
          <div className="grid-2">
            {creators.data.items.map((creator) => (
              <div className="card" key={creator.id}>
                <strong>{creator.display_name}</strong>
                <div className="small muted">@{creator.username}</div>
                <div className="small muted">{creator.category} · {[creator.location, creator.state, creator.country].filter(Boolean).join(', ') || 'Location not set'} · {creator.availability || 'availability not set'}</div>
                <p className="small">{creator.bio}</p>
                <div className="small">Audience figures: {creator.audience_source.replaceAll('_', ' ')}</div>
                {creator.portfolio_url ? <a href={creator.portfolio_url} target="_blank" rel="noreferrer">Portfolio</a> : null}
                <div className="stack mt-1">{creator.platforms.map((item) => <div className="small" key={`${creator.id}-${item.platform}`}>
                  <a href={item.url} target="_blank" rel="noreferrer">{item.platform}</a>
                  {item.followers !== null ? ` · ${item.followers.toLocaleString()} self-reported followers` : ''}
                  {item.rates.map((rate) => <span key={rate.deliverable}> · {rate.deliverable}: {formatINR(rate.rate_paise)}</span>)}
                </div>)}</div>
                <div className="row mt-1">
                  <button className="btn btn-ghost btn-sm" disabled={busy === `shortlist:${creator.id}`} onClick={() => void toggleShortlist(creator)}>
                    {creator.is_shortlisted ? 'Remove from shortlist' : 'Save creator'}
                  </button>
                  {campaigns.data?.filter((item) => ['approved', 'active'].includes(item.status)).map((campaign) => (
                    <button className="btn btn-ghost btn-sm" key={campaign.id} disabled={busy === `${campaign.id}:${creator.id}`} onClick={() => void invite(campaign, creator)}>Invite · {campaign.title}</button>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : <EmptyState title="No creator profiles match these filters" />}
      </div>

      <div className="card mb-2">
        <h2>Creator shortlist</h2>
        {shortlist.loading ? <PageLoader /> : shortlist.data?.length ? (
          <div className="grid-2">{shortlist.data.map((creator) => (
            <article className="card" key={creator.id}>
              <h3><Link to={`/creators/${creator.id}`}>{creator.display_name}</Link></h3>
              <div className="small muted">@{creator.username} · {creator.category}{creator.location ? ` · ${creator.location}` : ''}</div>
              <button className="btn btn-ghost btn-sm mt-1" disabled={busy === `shortlist:${creator.id}`} onClick={() => void toggleShortlist(creator)}>Remove</button>
            </article>
          ))}</div>
        ) : <EmptyState title="No saved creators yet" />}
      </div>

      <div className="card">
        <h2>Applications, agreements and submissions</h2>
        {collaborations.loading ? <PageLoader /> : collaborations.data?.length ? (
          <div className="stack">
            {collaborations.data.map((row) => (
              <div className="card" key={row.id}>
                <div className="row-between"><div><strong>{row.creator_name || 'Creator'}</strong><div className="small muted">{row.campaign_title} · {row.request_type}</div></div><StatusBadge status={row.status} /></div>
                {row.message ? <p className="small">{row.message}</p> : null}
                <div className="row">
                  {['applied', 'negotiating'].includes(row.status) ? <>
                    <button className="btn btn-primary btn-sm" disabled={busy === row.id} onClick={() => void respond(row, 'accept')}>Accept</button>
                    <button className="btn btn-ghost btn-sm" disabled={busy === row.id} onClick={() => void respond(row, 'reject')}>Decline</button>
                  </> : null}
                  {['accepted', 'negotiating', 'agreement_pending', 'active'].includes(row.status) ? <button className="btn btn-ghost btn-sm" disabled={busy === row.id} onClick={() => void saveAgreement(row)}>{row.status === 'active' ? 'Update payment status' : 'Set agreement / payment'}</button> : null}
                  {row.status === 'active' ? <button className="btn btn-primary btn-sm" disabled={busy === row.id} onClick={() => void completeCollaboration(row)}>Complete collaboration</button> : null}
                  {row.agreed_amount_paise !== null ? <span className="small">Agreed {formatINR(row.agreed_amount_paise)} · payment {row.payment_status}</span> : null}
                </div>
                {row.deliverables.map((item) => (
                  <div className="row-between mt-1" key={item.id}>
                    <div className="small">
                      <a href={item.content_url} target="_blank" rel="noreferrer">{item.platform} submission</a>
                      {' · '}<StatusBadge status={item.status} />
                      {item.revision_of_id ? ' · resubmission' : ''}
                      {item.review_note ? <div className="muted">{item.review_note}</div> : null}
                    </div>
                    <div className="row">
                      {item.status === 'pending' ? <>
                        <button className="btn btn-primary btn-sm" disabled={busy === item.id} onClick={() => void reviewDeliverable(item.id, 'approve')}>Approve</button>
                        <button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void reviewDeliverable(item.id, 'request_revision')}>Request revision</button>
                        <button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void reviewDeliverable(item.id, 'reject')}>Reject</button>
                      </> : null}
                      {item.status === 'approved' ? <button className="btn btn-ghost btn-sm" disabled={busy === item.id} onClick={() => void promote(item.id)}>Attach to product / page</button> : null}
                    </div>
                  </div>
                ))}
              </div>
            ))}
          </div>
        ) : <EmptyState title="No collaboration requests yet" />}
      </div>
      <p className="small muted mt-2"><Link to="/creator">Open your creator workspace</Link> · Instagram account authorization is not yet connected.</p>
    </>
  )
}
