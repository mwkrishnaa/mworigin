import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api, queryString } from '../../lib/api'
import { formatINR } from '../../lib/format'
import { useApi } from '../../lib/useApi'
import type {
  BrandAccount,
  BrandCampaign,
  ApprovedPromotion,
  CollaborationRecord,
  Page,
  Product,
} from '../../lib/types'

export const BRAND_STUDIO_ROUTES = [
  '/brand', '/brand/campaigns', '/brand/campaigns/new', '/brand/ad-groups', '/brand/ads',
  '/brand/creative-studio', '/brand/media-library', '/brand/audiences', '/brand/placements',
  '/brand/creators', '/brand/partnerships', '/brand/catalog', '/brand/promotions',
  '/brand/leads', '/brand/analytics', '/brand/experiments', '/brand/billing',
  '/brand/integrations', '/brand/developer', '/brand/team', '/brand/settings',
] as const

export function UnavailableStudioScreen({
  title,
  description,
  dependency,
  actions,
}: {
  title: string
  description: string
  dependency: string
  actions?: React.ReactNode
}) {
  return (
    <div className="studio-page">
      <div className="page-head">
        <div><div className="eyebrow">Brand Studio</div><h1>{title}</h1></div>
      </div>
      <div className="studio-unavailable card">
        <span className="studio-unavailable-icon">i</span>
        <div>
          <strong>API dependency not available</strong>
          <p>{description}</p>
          <div className="small muted">Missing: {dependency}</div>
        </div>
        {actions ? <div className="studio-unavailable-actions">{actions}</div> : null}
      </div>
    </div>
  )
}

export function StudioAdGroups() {
  return <UnavailableStudioScreen
    title="Ad groups"
    description="Ad groups require a separate campaign-adset delivery model. The existing backend stores placements and audience metadata at campaign level."
    dependency="Ad group CRUD, optimization goals, schedules and ad-set delivery APIs"
  />
}

export function StudioAds() {
  return <UnavailableStudioScreen
    title="Ads"
    description="Individual ad units and ad-level delivery are not represented in the current schema."
    dependency="Ad CRUD, ad status, creative assignment and delivery APIs"
    actions={<Link className="btn btn-primary" to="/brand/creative-studio">Open creative studio</Link>}
  />
}

export function StudioCreativeStudio() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const collaborations = useApi<CollaborationRecord[]>(
    accountId ? `/brand/collaborations${queryString({ brand_account_id: accountId })}` : null,
    [accountId],
  )
  const deliverables = (collaborations.data ?? []).flatMap((row) => row.deliverables.map((deliverable) => ({ ...deliverable, campaignTitle: row.campaign_title, creatorName: row.creator_name })))
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Creative management</div><h1>Creative studio</h1></div></div>
      <ErrorNote message={accounts.error || collaborations.error} />
      {accounts.loading || collaborations.loading ? <PageLoader /> : deliverables.length ? (
        <div className="studio-content-grid">
          {deliverables.map((item) => (
            <div className="card studio-creative-card" key={item.id}>
              <div className="studio-creative-preview">{item.platform.replaceAll('_', ' ')}</div>
              <strong>{item.campaignTitle}</strong>
              <div className="small muted">Creator: {item.creatorName}</div>
              <div className="row mt-1"><StatusBadge status={item.status} /><a className="link" href={item.content_url} target="_blank" rel="noreferrer">Open creative</a></div>
            </div>
          ))}
        </div>
      ) : <EmptyState title="No submitted deliverables" action={<Link className="btn btn-primary" to="/brand/campaigns">Open campaigns</Link>} />}
      <div className="alert alert-info mt-2">Media upload, desktop/mobile previews, thumbnails and creative versioning require additional APIs and storage workflows.</div>
    </div>
  )
}

export function StudioMediaLibrary() {
  return <UnavailableStudioScreen
    title="Media library"
    description="The repository has upload patterns for some commerce and profile media, but no Brand ad-media library."
    dependency="Media library asset CRUD, folders, video thumbnails and reusable ad asset APIs"
  />
}

export function StudioAudiences() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const campaigns = useApi<BrandCampaign[]>(accountId ? `/brand/campaigns${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const audiences = (campaigns.data ?? []).filter((campaign) => campaign.target_city || campaign.target_category || campaign.target_interests?.length)
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Audience configuration</div><h1>Audiences</h1></div></div>
      <ErrorNote message={accounts.error || campaigns.error} />
      {accounts.loading || campaigns.loading ? <PageLoader /> : audiences.length ? (
        <div className="table-wrap"><table><thead><tr><th>Campaign audience</th><th>City</th><th>Category</th><th>Interests</th></tr></thead><tbody>{audiences.map((campaign) => <tr key={campaign.id}><td><strong>{campaign.title}</strong></td><td>{campaign.target_city || 'All cities'}</td><td>{campaign.target_category || 'All categories'}</td><td>{campaign.target_interests?.join(', ') || 'None'}</td></tr>)}</tbody></table></div>
      ) : <EmptyState title="No campaign audience metadata" />}
      <div className="alert alert-warning mt-2">Custom audiences, exclusions, retargeting pools and age/language targeting do not exist in the current backend.</div>
    </div>
  )
}

export function StudioPlacements() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const campaigns = useApi<BrandCampaign[]>(accountId ? `/brand/campaigns${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const placements = Array.from(new Set((campaigns.data ?? []).flatMap((campaign) => campaign.placements ?? [])))
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Placement management</div><h1>Placements</h1></div></div>
      <ErrorNote message={accounts.error || campaigns.error} />
      {accounts.loading || campaigns.loading ? <PageLoader /> : placements.length ? (
        <div className="studio-choice-grid">{placements.map((placement) => <div className="studio-choice selected" key={placement}><strong>{placement.replaceAll('_', ' ')}</strong><span>Used by one or more campaigns</span></div>)}</div>
      ) : <EmptyState title="No campaign placements" />}
      <div className="alert alert-info mt-2">Available placement names are campaign metadata. There is no ad-placement engine or network impression tracking.</div>
    </div>
  )
}

export function StudioPartnerships() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const collaborations = useApi<CollaborationRecord[]>(
    accountId ? `/brand/collaborations${queryString({ brand_account_id: accountId })}` : null,
    [accountId],
  )
  const [status, setStatus] = useState('all')
  const rows = (collaborations.data ?? []).filter((row) => status === 'all' || row.status === status)
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Creator authorizations</div><h1>Partnerships</h1></div></div>
      <div className="tabs">{['all', 'applied', 'invited', 'active', 'completed', 'cancelled'].map((value) => <button type="button" className={status === value ? 'active' : ''} key={value} onClick={() => setStatus(value)}>{value.replaceAll('_', ' ')}</button>)}</div>
      <ErrorNote message={accounts.error || collaborations.error} />
      {accounts.loading || collaborations.loading ? <PageLoader /> : rows.length ? (
        <div className="table-wrap"><table><thead><tr><th>Creator</th><th>Campaign</th><th>Request</th><th>Status</th><th>Deliverables</th></tr></thead><tbody>{rows.map((row) => <tr key={row.id}><td><strong>{row.creator_name}</strong></td><td>{row.campaign_title}</td><td>{row.request_type}</td><td><StatusBadge status={row.status} /></td><td>{row.deliverables.length}</td></tr>)}</tbody></table></div>
      ) : <EmptyState title={`No ${status === 'all' ? '' : status} partnerships`} />}
    </div>
  )
}

export function StudioCatalog() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const products = useApi<Page<Product>>(accountId ? `/brand/products${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const [query, setQuery] = useState('')
  const rows = (products.data?.items ?? []).filter((product) => `${product.name} ${product.sku ?? ''}`.toLowerCase().includes(query.toLowerCase()))
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Commerce assets</div><h1>Product catalog</h1></div></div>
      <div className="studio-toolbar"><input className="studio-search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search products" /></div>
      <ErrorNote message={accounts.error || products.error} />
      {accounts.loading || products.loading ? <PageLoader /> : rows.length ? (
        <div className="studio-catalog-grid">{rows.map((product) => <div className="card studio-product-card" key={product.id}><div className="studio-product-media">{product.name.slice(0, 1).toUpperCase()}</div><strong>{product.name}</strong><div className="small muted">{product.sku || 'No SKU'} · {product.city || 'Location unavailable'}</div><div className="row-between mt-1"><StatusBadge status={product.status} /><strong>{formatINR(product.price_paise)}</strong></div></div>)}</div>
      ) : <EmptyState title="No catalog products" />}
    </div>
  )
}

export function StudioPromotions() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const promotions = useApi<ApprovedPromotion[]>(
    accountId ? `/brand/promotions${queryString({ brand_account_id: accountId })}` : null,
    [accountId],
  )
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  async function unpublish(id: string) {
    setBusy(id)
    setError('')
    try { await api.del(`/brand/promotions/${id}${queryString({ brand_account_id: accountId })}`); await promotions.reload() }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Could not unpublish promotion.') }
    finally { setBusy('') }
  }
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Sponsored content</div><h1>Promotions</h1></div></div>
      <ErrorNote message={accounts.error || promotions.error || error} />
      {accounts.loading || promotions.loading ? <PageLoader /> : promotions.data?.length ? (
        <div className="table-wrap"><table><thead><tr><th>Creator</th><th>Platform</th><th>Status</th><th>Action</th></tr></thead><tbody>{promotions.data.map((promotion) => <tr key={promotion.id}><td><strong>{promotion.creator_name}</strong></td><td>{promotion.platform}</td><td><StatusBadge status={promotion.status} /></td><td><button className="btn btn-ghost btn-sm" type="button" disabled={busy === promotion.id} onClick={() => void unpublish(promotion.id)}>Unpublish</button></td></tr>)}</tbody></table></div>
      ) : <EmptyState title="No approved promotions" />}
    </div>
  )
}

export function StudioUnavailable({
  title,
  description,
  dependency,
}: {
  title: string
  description: string
  dependency: string
}) {
  return <UnavailableStudioScreen title={title} description={description} dependency={dependency} />
}

export function CampaignManager() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const campaignPath = accountId ? `/brand/campaigns${queryString({ brand_account_id: accountId })}` : null
  const campaigns = useApi<BrandCampaign[]>(campaignPath, [accountId])
  const [query, setQuery] = useState(searchParams.get('q') ?? '')
  const [status, setStatus] = useState('all')
  const [objective, setObjective] = useState('all')
  const [sort, setSort] = useState<'title' | 'budget' | 'created'>('created')
  const [page, setPage] = useState(1)
  const [selected, setSelected] = useState<string[]>([])
  const [drawer, setDrawer] = useState<BrandCampaign | null>(null)
  const [busy, setBusy] = useState('')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [columnMenu, setColumnMenu] = useState(false)
  const [columns, setColumns] = useState({
    delivery: true,
    budget: true,
    objective: true,
    dates: true,
  })

  useEffect(() => {
    const next = searchParams.get('q')
    if (next !== null) setQuery(next)
  }, [searchParams])

  const filtered = useMemo(() => {
    const needle = query.trim().toLowerCase()
    const rows = (campaigns.data ?? []).filter((campaign) =>
      (status === 'all' || campaign.status === status) &&
      (objective === 'all' || campaign.objective === objective) &&
      (!needle || `${campaign.title} ${campaign.product_name} ${campaign.business_name}`.toLowerCase().includes(needle))
    )
    return [...rows].sort((a, b) => {
      if (sort === 'title') return a.title.localeCompare(b.title)
      if (sort === 'budget') return b.budget_paise - a.budget_paise
      return b.id.localeCompare(a.id)
    })
  }, [campaigns.data, objective, query, sort, status])

  const pageSize = 10
  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize))
  const visible = filtered.slice((page - 1) * pageSize, page * pageSize)
  const objectives = Array.from(new Set((campaigns.data ?? []).map((campaign) => campaign.objective)))
  const allVisibleSelected = visible.length > 0 && visible.every((campaign) => selected.includes(campaign.id))

  async function runAction(key: string, action: () => Promise<unknown>) {
    setBusy(key)
    setError('')
    setNotice('')
    try {
      await action()
      await campaigns.reload()
      setSelected([])
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'The action could not be completed.')
    } finally {
      setBusy('')
    }
  }

  async function duplicate(campaign: BrandCampaign) {
    await runAction(`duplicate:${campaign.id}`, async () => {
      await api.post('/brand/campaigns', {
        brand_account_id: accountId,
        title: `${campaign.title} (copy)`,
        brief: campaign.brief,
        product_id: campaign.product_id,
        website_id: campaign.website_id,
        objective: campaign.objective,
        placements: campaign.placements,
        creator_required: campaign.creator_required ?? false,
        target_city: campaign.target_city,
        target_category: campaign.target_category,
        target_interests: campaign.target_interests ?? [],
        budget_paise: campaign.budget_paise,
        creator_budget_paise: campaign.creator_budget_paise ?? 0,
        affiliate_budget_paise: campaign.affiliate_budget_paise ?? 0,
        starts_at: campaign.starts_at,
        ends_at: campaign.ends_at,
      })
      setNotice('Campaign duplicated and submitted for review.')
    })
  }

  function toggleAllVisible() {
    setSelected((current) => allVisibleSelected
      ? current.filter((id) => !visible.some((campaign) => campaign.id === id))
      : Array.from(new Set([...current, ...visible.map((campaign) => campaign.id)])))
  }

  function applySearch(value: string) {
    setQuery(value)
    setPage(1)
    const next = new URLSearchParams(searchParams)
    if (value) next.set('q', value)
    else next.delete('q')
    setSearchParams(next)
  }

  return (
    <div className="studio-page">
      <div className="page-head">
        <div><div className="eyebrow">Campaign management</div><h1>Campaigns</h1><p>Manage campaign setup and collaboration delivery.</p></div>
        <Link className="btn btn-primary" to="/brand/campaigns/new">Create campaign</Link>
      </div>
      <ErrorNote message={accounts.error || campaigns.error || error} />
      {notice ? <div className="alert alert-success mb-2">{notice}</div> : null}

      <div className="studio-toolbar">
        <input
          className="studio-search"
          value={query}
          onChange={(event) => applySearch(event.target.value)}
          placeholder="Search campaigns"
          aria-label="Search campaigns"
        />
        <select value={objective} onChange={(event) => { setObjective(event.target.value); setPage(1) }} aria-label="Campaign objective">
          <option value="all">All objectives</option>
          {objectives.map((value) => <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>)}
        </select>
        <select value={sort} onChange={(event) => setSort(event.target.value as 'title' | 'budget' | 'created')} aria-label="Sort campaigns">
          <option value="created">Newest first</option>
          <option value="title">Name</option>
          <option value="budget">Highest budget</option>
        </select>
        <div className="studio-column-control">
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setColumnMenu((value) => !value)} aria-expanded={columnMenu}>Columns</button>
          {columnMenu ? (
            <div className="studio-column-menu">
              {Object.entries(columns).map(([key, checked]) => (
                <label className="checkbox" key={key}>
                  <input type="checkbox" checked={checked} onChange={(event) => setColumns((current) => ({ ...current, [key]: event.target.checked }))} />
                  {key.replaceAll(/([A-Z])/g, ' $1')}
                </label>
              ))}
            </div>
          ) : null}
        </div>
      </div>

      <div className="tabs" role="tablist" aria-label="Campaign status">
        {['all', 'pending_review', 'approved', 'active', 'paused', 'rejected', 'completed'].map((value) => (
          <button key={value} className={status === value ? 'active' : ''} type="button" onClick={() => { setStatus(value); setPage(1) }}>
            {value === 'all' ? 'All campaigns' : value.replaceAll('_', ' ')}
          </button>
        ))}
      </div>

      {selected.length ? (
        <div className="studio-bulk-bar">
          <strong>{selected.length} selected</strong>
          <button
            className="btn btn-ghost btn-sm"
            type="button"
            disabled={busy !== ''}
            onClick={() => void runAction('bulk-pause', async () => {
              for (const id of selected) await api.post(`/brand/campaigns/${id}/pause${queryString({ brand_account_id: accountId })}`)
              setNotice('Selected active campaigns paused.')
            })}
          >
            Pause
          </button>
          <button
            className="btn btn-ghost btn-sm"
            type="button"
            disabled={busy !== ''}
            onClick={() => void runAction('bulk-activate', async () => {
              for (const id of selected) await api.post(`/brand/campaigns/${id}/activate${queryString({ brand_account_id: accountId })}`)
              setNotice('Selected approved campaigns activated.')
            })}
          >
            Activate
          </button>
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setSelected([])}>Clear</button>
        </div>
      ) : null}

      {accounts.loading || campaigns.loading ? <PageLoader /> : filtered.length ? (
        <div className="table-wrap">
          <table className="studio-table">
            <thead>
              <tr>
                <th><input type="checkbox" checked={allVisibleSelected} onChange={toggleAllVisible} aria-label="Select visible campaigns" /></th>
                <th>Campaign</th>
                {columns.delivery ? <th>Delivery</th> : null}
                {columns.budget ? <th>Budget</th> : null}
                {columns.objective ? <th>Objective</th> : null}
                {columns.dates ? <th>Dates</th> : null}
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {visible.map((campaign) => (
                <tr key={campaign.id}>
                  <td><input type="checkbox" checked={selected.includes(campaign.id)} onChange={(event) => setSelected((current) => event.target.checked ? [...current, campaign.id] : current.filter((id) => id !== campaign.id))} aria-label={`Select ${campaign.title}`} /></td>
                  <td>
                    <button className="studio-table-title" type="button" onClick={() => setDrawer(campaign)}>{campaign.title}</button>
                    <div className="small muted">{campaign.product_name || campaign.business_name}</div>
                  </td>
                  {columns.delivery ? <td><StatusBadge status={campaign.status} /></td> : null}
                  {columns.budget ? <td>{formatINR(campaign.budget_paise)}</td> : null}
                  {columns.objective ? <td>{campaign.objective.replaceAll('_', ' ')}</td> : null}
                  {columns.dates ? <td><span className="small">{campaign.starts_at ? new Date(campaign.starts_at).toLocaleDateString() : 'Start not set'}</span><div className="small muted">{campaign.ends_at ? new Date(campaign.ends_at).toLocaleDateString() : 'No end date'}</div></td> : null}
                  <td>
                    <div className="studio-row-actions">
                      {['approved', 'paused'].includes(campaign.status) ? (
                        <button className="link" type="button" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(`/brand/campaigns/${campaign.id}/activate${queryString({ brand_account_id: accountId })}`))}>Activate</button>
                      ) : null}
                      {campaign.status === 'active' ? (
                        <button className="link" type="button" disabled={busy === campaign.id} onClick={() => void runAction(campaign.id, () => api.post(`/brand/campaigns/${campaign.id}/pause${queryString({ brand_account_id: accountId })}`))}>Pause</button>
                      ) : null}
                      {campaign.status !== 'active' && campaign.status !== 'completed' ? (
                        <Link className="link" to={`/brand/campaigns/new?edit=${campaign.id}`}>Edit</Link>
                      ) : null}
                      <button className="link" type="button" disabled={busy === `duplicate:${campaign.id}`} onClick={() => void duplicate(campaign)}>Duplicate</button>
                      <button className="link studio-danger-link" type="button" disabled title="Delete requires a backend delete/archive API">Delete</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <EmptyState title="No campaigns match this view" action={<Link className="btn btn-primary" to="/brand/campaigns/new">Create campaign</Link>} />}

      {filtered.length ? (
        <div className="studio-pagination">
          <span className="small muted">{filtered.length} campaigns</span>
          <div className="row">
            <button className="btn btn-ghost btn-sm" type="button" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>Previous</button>
            <span className="small">Page {page} of {pageCount}</span>
            <button className="btn btn-ghost btn-sm" type="button" disabled={page >= pageCount} onClick={() => setPage((value) => value + 1)}>Next</button>
          </div>
        </div>
      ) : null}

      {drawer ? (
        <div className="app-drawer-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setDrawer(null) }}>
          <aside className="app-drawer" aria-label="Campaign details">
            <div className="app-drawer-head">
              <div className="grow"><div className="eyebrow">Campaign details</div><h2>{drawer.title}</h2></div>
              <button className="icon-btn" type="button" aria-label="Close campaign details" onClick={() => setDrawer(null)}>×</button>
            </div>
            <div className="app-drawer-body">
              <div className="studio-detail-grid">
                <div><span>Status</span><StatusBadge status={drawer.status} /></div>
                <div><span>Objective</span><strong>{drawer.objective.replaceAll('_', ' ')}</strong></div>
                <div><span>Budget</span><strong>{formatINR(drawer.budget_paise)}</strong></div>
                <div><span>Applications</span><strong>{drawer.application_count}</strong></div>
              </div>
              <div className="card">
                <h3>Campaign brief</h3>
                <p>{drawer.brief}</p>
              </div>
              <div className="card">
                <h3>Placement history</h3>
                {(drawer.placements ?? []).map((placement) => <span className="badge mb-1" key={placement}>{placement.replaceAll('_', ' ')}</span>)}
              </div>
              <div className="row">
                {drawer.status !== 'active' && drawer.status !== 'completed' ? <Link className="btn btn-primary" to={`/brand/campaigns/new?edit=${drawer.id}`}>Edit campaign</Link> : null}
                <button className="btn btn-ghost" type="button" onClick={() => void duplicate(drawer)}>Duplicate</button>
              </div>
            </div>
          </aside>
        </div>
      ) : null}
    </div>
  )
}

const initialWizard = {
  objective: 'brand_awareness',
  title: '',
  brief: '',
  productId: '',
  websiteId: '',
  budget: '',
  creatorBudget: '',
  affiliateBudget: '',
  startsAt: '',
  endsAt: '',
  city: '',
  category: '',
  interests: '',
  placements: ['discover', 'creator_content'],
  format: 'single_image',
  destination: '',
  cta: 'Learn more',
  primaryText: '',
  headline: '',
  disclosure: '',
  tracking: '',
}

export function CampaignWizard() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const editId = params.get('edit')
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const accountId = accounts.data?.[0]?.id ?? ''
  const campaigns = useApi<BrandCampaign[]>(accountId ? `/brand/campaigns${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const products = useApi<Page<Product>>(accountId ? `/brand/products${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const stores = useApi<{ id: string; name: string }[]>(accountId ? `/brand/stores${queryString({ brand_account_id: accountId })}` : null, [accountId])
  const [step, setStep] = useState(0)
  const [form, setForm] = useState(initialWizard)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [saving, setSaving] = useState(false)
  const [loadedEdit, setLoadedEdit] = useState(false)

  useEffect(() => {
    if (!editId || loadedEdit || !campaigns.data) return
    const campaign = campaigns.data.find((row) => row.id === editId)
    if (!campaign) return
    setForm({
      ...initialWizard,
      objective: campaign.objective,
      title: campaign.title,
      brief: campaign.brief,
      productId: campaign.product_id ?? '',
      websiteId: campaign.website_id ?? '',
      budget: String(campaign.budget_paise / 100),
      creatorBudget: String((campaign.creator_budget_paise ?? 0) / 100),
      affiliateBudget: String((campaign.affiliate_budget_paise ?? 0) / 100),
      startsAt: campaign.starts_at ? campaign.starts_at.slice(0, 16) : '',
      endsAt: campaign.ends_at ? campaign.ends_at.slice(0, 16) : '',
      city: campaign.target_city,
      category: campaign.target_category,
      interests: (campaign.target_interests ?? []).join(', '),
      placements: campaign.placements,
    })
    setLoadedEdit(true)
  }, [campaigns.data, editId, loadedEdit])

  useEffect(() => {
    if (editId) return
    const saved = localStorage.getItem('mw-brand-campaign-draft')
    if (!saved) return
    try { setForm({ ...initialWizard, ...JSON.parse(saved) }) } catch { /* Ignore malformed local drafts. */ }
  }, [editId])

  useEffect(() => {
    if (editId) return
    localStorage.setItem('mw-brand-campaign-draft', JSON.stringify(form))
  }, [form, editId])

  useEffect(() => {
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [])

  const steps = ['Objective', 'Campaign', 'Budget', 'Audience', 'Placements', 'Creative', 'Destination', 'Review']
  function update<K extends keyof typeof form>(key: K, value: (typeof form)[K]) {
    setForm((current) => ({ ...current, [key]: value }))
  }
  function validate() {
    if (step === 1 && (form.title.trim().length < 3 || form.brief.trim().length < 10)) return 'Enter a campaign name and a brief of at least 10 characters.'
    if (step === 2 && form.startsAt && form.endsAt && new Date(form.endsAt) <= new Date(form.startsAt)) return 'Campaign end must be after its start.'
    if (step === 4 && form.placements.length === 0) return 'Select at least one placement.'
    if (step === 5 && !form.primaryText.trim() && !form.headline.trim()) return 'Add primary text or a headline for the ad creative.'
    if (step === 6 && !form.destination.trim()) return 'Enter a destination URL or leave a clear Marketplace destination state.'
    return ''
  }
  function next() {
    const message = validate()
    if (message) { setError(message); return }
    setError('')
    setStep((value) => Math.min(7, value + 1))
  }
  function saveDraft() {
    localStorage.setItem('mw-brand-campaign-draft', JSON.stringify(form))
    setNotice('Draft saved in this browser. It is not submitted to the campaign API.')
  }
  async function publish() {
    setSaving(true)
    setError('')
    setNotice('')
    try {
      if (!accountId) throw new Error('Connect or create a Brand account before publishing.')
      const payload = {
        brand_account_id: accountId,
        title: form.title,
        brief: form.brief,
        product_id: form.productId || null,
        website_id: form.websiteId || null,
        objective: form.objective,
        placements: form.placements,
        creator_required: true,
        target_city: form.city,
        target_category: form.category,
        target_interests: form.interests.split(',').map((item) => item.trim()).filter(Boolean),
        budget_paise: Math.round(Number(form.budget || 0) * 100),
        creator_budget_paise: Math.round(Number(form.creatorBudget || 0) * 100),
        affiliate_budget_paise: Math.round(Number(form.affiliateBudget || 0) * 100),
        starts_at: form.startsAt ? new Date(form.startsAt).toISOString() : null,
        ends_at: form.endsAt ? new Date(form.endsAt).toISOString() : null,
      }
      if (editId) await api.put(`/brand/campaigns/${editId}${queryString({ brand_account_id: accountId })}`, payload)
      else await api.post('/brand/campaigns', payload)
      localStorage.removeItem('mw-brand-campaign-draft')
      navigate('/brand/campaigns')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not publish campaign.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="studio-page studio-wizard-page">
      <div className="studio-wizard-head">
        <div><div className="eyebrow">Campaign setup</div><h1>{editId ? 'Edit campaign' : 'Create campaign'}</h1></div>
        <button className="btn btn-ghost" type="button" onClick={saveDraft}>Save draft</button>
      </div>
      <div className="studio-progress" aria-label="Campaign setup progress">
        {steps.map((label, index) => (
          <button type="button" key={label} className={index === step ? 'active' : index < step ? 'complete' : ''} onClick={() => index <= step && setStep(index)}>
            <span>{index + 1}</span>{label}
          </button>
        ))}
      </div>
      {notice ? <div className="alert alert-success mb-2">{notice}</div> : null}
      {error ? <div className="alert alert-error mb-2" role="alert">{error}</div> : null}
      <div className="studio-wizard-layout">
        <div className="card studio-wizard-body">
          {step === 0 ? (
            <div>
              <h2>Choose a campaign objective</h2>
              <p className="muted">Set the business outcome before configuring delivery.</p>
              <div className="studio-choice-grid">
                {[
                  ['brand_awareness', 'Brand awareness', 'Reach relevant business audiences'],
                  ['product_discovery', 'Product discovery', 'Promote a product or catalogue'],
                  ['store_visits', 'Store visits', 'Drive visits to a connected website'],
                  ['enquiries', 'Enquiries', 'Encourage direct buyer enquiries'],
                  ['sales', 'Sales', 'Promote a commerce-ready offer'],
                ].map(([value, title, description]) => (
                  <label className={`studio-choice ${form.objective === value ? 'selected' : ''}`} key={value}>
                    <input type="radio" name="objective" checked={form.objective === value} onChange={() => update('objective', value)} />
                    <strong>{title}</strong><span>{description}</span>
                  </label>
                ))}
              </div>
            </div>
          ) : null}
          {step === 1 ? (
            <div className="stack">
              <h2>Campaign name and settings</h2>
              <label className="field">Campaign name<input value={form.title} onChange={(event) => update('title', event.target.value)} maxLength={160} /></label>
              <label className="field">Creator brief<textarea value={form.brief} onChange={(event) => update('brief', event.target.value)} maxLength={5000} /></label>
              <div className="grid-2">
                <label className="field">Existing product<select value={form.productId} onChange={(event) => update('productId', event.target.value)}><option value="">Business page promotion</option>{(products.data?.items ?? []).map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}</select></label>
                <label className="field">Existing store<select value={form.websiteId} onChange={(event) => update('websiteId', event.target.value)}><option value="">All connected pages</option>{(stores.data ?? []).map((store) => <option key={store.id} value={store.id}>{store.name}</option>)}</select></label>
              </div>
            </div>
          ) : null}
          {step === 2 ? (
            <div className="stack">
              <h2>Budget and schedule</h2>
              <div className="grid-2">
                <label className="field">Advertising budget (₹)<input type="number" min="0" step="0.01" value={form.budget} onChange={(event) => update('budget', event.target.value)} /></label>
                <label className="field">Creator compensation (₹)<input type="number" min="0" step="0.01" value={form.creatorBudget} onChange={(event) => update('creatorBudget', event.target.value)} /></label>
                <label className="field">Affiliate commission (₹)<input type="number" min="0" step="0.01" value={form.affiliateBudget} onChange={(event) => update('affiliateBudget', event.target.value)} /></label>
                <label className="field">Start date and time<input type="datetime-local" value={form.startsAt} onChange={(event) => update('startsAt', event.target.value)} /></label>
                <label className="field">End date and time<input type="datetime-local" value={form.endsAt} onChange={(event) => update('endsAt', event.target.value)} /></label>
              </div>
              <div className="alert alert-info">MinuteWay does not collect advertising spend or creator payouts in this implementation.</div>
            </div>
          ) : null}
          {step === 3 ? (
            <div className="stack">
              <h2>Audience</h2>
              <div className="grid-2">
                <label className="field">Target city<input value={form.city} onChange={(event) => update('city', event.target.value)} placeholder="All cities" /></label>
                <label className="field">Target category<input value={form.category} onChange={(event) => update('category', event.target.value)} placeholder="All categories" /></label>
              </div>
              <label className="field">Audience interests<input value={form.interests} onChange={(event) => update('interests', event.target.value)} placeholder="Toys, family activities, handicrafts" /><span className="hint">Comma-separated; currently saved as campaign targeting metadata.</span></label>
              <div className="alert alert-warning">Age, detailed demographics and custom retargeting audiences are not supported by the current backend API.</div>
            </div>
          ) : null}
          {step === 4 ? (
            <div>
              <h2>Placements</h2>
              <p className="muted">Choose supported campaign content placements. The ad-network placement engine is not connected.</p>
              <div className="studio-choice-grid">
                {['discover', 'offers', 'products', 'creator_content', 'business_page'].map((placement) => (
                  <label className={`studio-choice ${form.placements.includes(placement) ? 'selected' : ''}`} key={placement}>
                    <input type="checkbox" checked={form.placements.includes(placement)} onChange={() => update('placements', form.placements.includes(placement) ? form.placements.filter((value) => value !== placement) : [...form.placements, placement])} />
                    <strong>{placement.replaceAll('_', ' ')}</strong><span>Campaign placement</span>
                  </label>
                ))}
              </div>
            </div>
          ) : null}
          {step === 5 ? (
            <div className="stack">
              <h2>Creative and ad format</h2>
              <label className="field">Format<select value={form.format} onChange={(event) => update('format', event.target.value)}><option value="single_image">Single image</option><option value="single_video">Single video</option><option value="carousel">Carousel</option><option value="creator_content">Creator content</option></select></label>
              <label className="field">Primary text<textarea value={form.primaryText} onChange={(event) => update('primaryText', event.target.value)} /></label>
              <label className="field">Headline<input value={form.headline} onChange={(event) => update('headline', event.target.value)} /></label>
              <div className="alert alert-info">Media upload and ad-creative version APIs are not yet implemented. Campaign copy is stored in the existing brief field.</div>
            </div>
          ) : null}
          {step === 6 ? (
            <div className="stack">
              <h2>Destination and tracking</h2>
              <label className="field">Destination URL<input value={form.destination} onChange={(event) => update('destination', event.target.value)} placeholder="/discover or https://..." /></label>
              <label className="field">Call to action<select value={form.cta} onChange={(event) => update('cta', event.target.value)}><option>Learn more</option><option>Shop now</option><option>Send enquiry</option><option>Visit store</option></select></label>
              <label className="field">Tracking reference<input value={form.tracking} onChange={(event) => update('tracking', event.target.value)} placeholder="Optional campaign or external tracking label" /></label>
              <div className="alert alert-warning">Pixel IDs, conversion events and ad click attribution are not currently available.</div>
            </div>
          ) : null}
          {step === 7 ? (
            <div>
              <h2>Review and publish</h2>
              <div className="studio-review-grid">
                <div><span>Objective</span><strong>{form.objective.replaceAll('_', ' ')}</strong></div>
                <div><span>Campaign</span><strong>{form.title}</strong></div>
                <div><span>Budget</span><strong>{formatINR(Math.round(Number(form.budget || 0) * 100))}</strong></div>
                <div><span>Audience</span><strong>{form.city || 'All cities'} · {form.category || 'All categories'}</strong></div>
                <div><span>Placements</span><strong>{form.placements.join(', ')}</strong></div>
                <div><span>Format</span><strong>{form.format.replaceAll('_', ' ')}</strong></div>
              </div>
              <div className="alert alert-info mt-2">Publishing submits the campaign for admin review. No ads or spend are activated automatically.</div>
            </div>
          ) : null}
        </div>
        <aside className="card studio-wizard-summary">
          <h3>Campaign summary</h3>
          <strong>{form.title || 'Untitled campaign'}</strong>
          <p className="small muted">{form.objective.replaceAll('_', ' ')}</p>
          <div className="studio-summary-row"><span>Budget</span><strong>{formatINR(Math.round(Number(form.budget || 0) * 100))}</strong></div>
          <div className="studio-summary-row"><span>Placements</span><strong>{form.placements.length}</strong></div>
          <div className="studio-summary-row"><span>Audience</span><strong>{form.city || 'All locations'}</strong></div>
        </aside>
      </div>
      <div className="studio-wizard-footer">
        <button className="btn btn-ghost" type="button" disabled={step === 0} onClick={() => setStep((value) => value - 1)}>Previous</button>
        {step < 7 ? <button className="btn btn-primary" type="button" onClick={next}>Continue</button> : (
          <button className="btn btn-primary" type="button" disabled={saving} onClick={() => void publish()}>{saving ? 'Publishing…' : editId ? 'Save and resubmit' : 'Submit for review'}</button>
        )}
      </div>
    </div>
  )
}
