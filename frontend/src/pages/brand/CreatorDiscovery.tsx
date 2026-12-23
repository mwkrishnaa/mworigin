import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api, queryString } from '../../lib/api'
import type { BrandAccount, BrandCampaign, CreatorProfile, Page } from '../../lib/types'
import { formatINR } from '../../lib/format'
import { useApi } from '../../lib/useApi'

type Filters = {
  q: string
  category: string
  location: string
  platform: string
  content_type: string
  min_verified_followers: string
  max_verified_followers: string
}

type BrandAnalytics = {
  available: boolean
  note: string
  metrics: { metric: string; value: number; source: string; captured_at: string }[]
}

const emptyFilters: Filters = {
  q: '',
  category: '',
  location: '',
  platform: '',
  content_type: '',
  min_verified_followers: '',
  max_verified_followers: '',
}

function platformRate(profile: CreatorProfile) {
  const rates = profile.platforms.flatMap((platform) => platform.rates)
  return rates.length ? Math.min(...rates.map((rate) => rate.rate_paise)) : null
}

export default function BrandCreatorDiscovery() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const [filters, setFilters] = useState(emptyFilters)
  const [applied, setApplied] = useState(emptyFilters)
  const [selected, setSelected] = useState<string[]>([])
  const [analytics, setAnalytics] = useState<Record<string, BrandAnalytics | { error: string }>>({})
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [campaignId, setCampaignId] = useState('')
  const brandId = accounts.data?.[0]?.id ?? ''
  const brandQuery = queryString({ brand_account_id: brandId })
  const campaigns = useApi<BrandCampaign[]>(brandId ? `/brand/campaigns${brandQuery}` : null, [brandQuery])
  const path = `/brand/creators${queryString({
    brand_account_id: brandId,
    q: applied.q,
    category: applied.category,
    location: applied.location,
    platform: applied.platform,
    content_type: applied.content_type,
    min_verified_followers: applied.min_verified_followers || undefined,
    max_verified_followers: applied.max_verified_followers || undefined,
  })}`
  const creators = useApi<Page<CreatorProfile>>(brandId ? path : null, [path])
  const compareProfiles = useMemo(
    () => (creators.data?.items ?? []).filter((profile) => selected.includes(profile.id)),
    [creators.data?.items, selected],
  )
  const activeCampaigns = campaigns.data?.filter((campaign) => campaign.status === 'active') ?? []

  async function toggleShortlist(profile: CreatorProfile) {
    setBusy(profile.id)
    setError('')
    setNotice('')
    try {
      const endpoint = `/brand/creators/${profile.id}/shortlist${brandQuery}`
      if (profile.is_shortlisted) await api.del(endpoint)
      else await api.post(endpoint)
      await creators.reload()
      setNotice(profile.is_shortlisted ? 'Creator removed from your shortlist.' : 'Creator added to your shortlist.')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update the shortlist.')
    } finally {
      setBusy('')
    }
  }

  async function loadAnalytics(profile: CreatorProfile) {
    setBusy(`analytics:${profile.id}`)
    setError('')
    setAnalytics((current) => {
      const next = { ...current }
      delete next[profile.id]
      return next
    })
    try {
      const result = await api.get<BrandAnalytics>(
        `/brand/creators/${profile.id}/analytics${brandQuery}`,
      )
      setAnalytics((current) => ({ ...current, [profile.id]: result }))
    } catch (reason) {
      setAnalytics((current) => ({
        ...current,
        [profile.id]: { error: reason instanceof Error ? reason.message : 'Analytics are not available.' },
      }))
    } finally {
      setBusy('')
    }
  }

  function renderAnalytics(profileId: string) {
    const result = analytics[profileId]
    if (!result) return null
    if ('error' in result) return <p className="small">{result.error}</p>
    if (result.available) {
      return (
        <div>
          {result.metrics.map((metric) => (
            <p className="small" key={metric.metric}>
              {metric.metric.replaceAll('_', ' ')}: <strong>{metric.value.toLocaleString()}</strong>
              {' · Meta API · '}{new Date(metric.captured_at).toLocaleString()}
            </p>
          ))}
        </div>
      )
    }
    return <p className="small">{result.note}</p>
  }

  async function invite(profile: CreatorProfile) {
    if (!campaignId) {
      setError('Choose an active campaign before sending an invitation.')
      return
    }
    setBusy(`invite:${profile.id}`)
    setError('')
    setNotice('')
    try {
      await api.post(`/brand/campaigns/${campaignId}/invite/${profile.id}${brandQuery}`, {
        message: 'We would like to invite you to discuss a campaign collaboration.',
      })
      setNotice(`Invitation sent to ${profile.display_name}.`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not send the invitation.')
    } finally {
      setBusy('')
    }
  }

  function toggleCompare(profileId: string) {
    setSelected((current) => current.includes(profileId)
      ? current.filter((id) => id !== profileId)
      : current.length < 3 ? [...current, profileId] : current)
  }

  function submitSearch(event: React.FormEvent) {
    event.preventDefault()
    setApplied(filters)
  }

  return (
    <div className="container section">
      <div className="breadcrumbs"><Link to="/brand/dashboard">Brand workspace</Link> / Creator discovery</div>
      <div className="page-head">
        <div><h1>Creator discovery</h1><p>Filter real creator profiles, compare offers, and review analytics only when they are shared.</p></div>
      </div>
      <ErrorNote message={error || accounts.error || campaigns.error || creators.error} />
      {notice ? <div className="alert alert-info mb-2">{notice}</div> : null}
      {!brandId && !accounts.loading ? <EmptyState title="Create a Brand profile first" description="Creator search is available to an authenticated Brand workspace." /> : null}
      {brandId ? (
        <>
          <form className="card mb-2" onSubmit={submitSearch}>
            <div className="grid-2">
              <label className="field">Creator name or username<input value={filters.q} onChange={(event) => setFilters({ ...filters, q: event.target.value })} /></label>
              <label className="field">Niche / category<input value={filters.category} onChange={(event) => setFilters({ ...filters, category: event.target.value })} /></label>
              <label className="field">Location<input value={filters.location} onChange={(event) => setFilters({ ...filters, location: event.target.value })} /></label>
              <label className="field">Platform
                <select value={filters.platform} onChange={(event) => setFilters({ ...filters, platform: event.target.value })}>
                  <option value="">All platforms</option>
                  {['instagram', 'youtube', 'tiktok', 'facebook', 'other'].map((value) => <option key={value}>{value}</option>)}
                </select>
              </label>
              <label className="field">Public content type
                <select value={filters.content_type} onChange={(event) => setFilters({ ...filters, content_type: event.target.value })}>
                  <option value="">Any content</option><option value="post">Post</option><option value="reel">Reel</option><option value="story">Story</option>
                </select>
              </label>
              <label className="field">Verified followers at least<input type="number" min="0" value={filters.min_verified_followers} onChange={(event) => setFilters({ ...filters, min_verified_followers: event.target.value })} /></label>
              <label className="field">Verified followers at most<input type="number" min="0" value={filters.max_verified_followers} onChange={(event) => setFilters({ ...filters, max_verified_followers: event.target.value })} /></label>
            </div>
            <p className="small muted">Verified follower filters include only creators who opted into Brand analytics sharing and have an active Meta insights permission. Self-reported figures are labelled separately.</p>
            <div className="row"><button className="btn btn-primary">Search creators</button><button type="button" className="btn btn-ghost" onClick={() => { setFilters(emptyFilters); setApplied(emptyFilters) }}>Clear filters</button></div>
          </form>

          <section className="mb-2">
            <div className="row-between"><h2>Matching creators</h2><label className="field">Invite to active campaign
              <select value={campaignId} onChange={(event) => setCampaignId(event.target.value)}>
                <option value="">Choose campaign</option>
                {activeCampaigns.map((campaign) => <option key={campaign.id} value={campaign.id}>{campaign.title}</option>)}
              </select>
            </label></div>
            {creators.loading ? <PageLoader /> : creators.data?.items.length ? (
              <div className="grid-2">
                {creators.data.items.map((profile) => (
                  <article className="card" key={profile.id}>
                    <div className="row-between">
                      <div><h3><Link to={`/brand/creators/${profile.id}`}>{profile.display_name}</Link></h3><p className="small muted">@{profile.username} · {profile.category}</p></div>
                      <StatusBadge status={profile.availability ?? 'available'} />
                    </div>
                    <p>{profile.bio || 'Creator profile'}</p>
                    <p className="small">{profile.location}{profile.state ? `, ${profile.state}` : ''}{profile.country ? ` · ${profile.country}` : ''}</p>
                    <div className="stack">
                      {profile.platforms.map((platform) => (
                        <div className="small" key={platform.platform}>
                          <a href={platform.url} target="_blank" rel="noreferrer">{platform.platform}</a>
                          {platform.followers != null ? ` · ${platform.followers.toLocaleString()} followers (self-reported)` : ''}
                          {platform.rates.map((rate) => <div key={`${platform.platform}:${rate.deliverable}`}>{rate.deliverable} · {formatINR(rate.rate_paise)}</div>)}
                        </div>
                      ))}
                    </div>
                    {profile.verified_followers != null ? (
                      <p className="small"><strong>{profile.verified_followers.toLocaleString()} verified Instagram followers</strong>
                        {profile.verified_followers_captured_at ? ` · updated ${new Date(profile.verified_followers_captured_at).toLocaleDateString()}` : ''}</p>
                    ) : <p className="small muted">No shared, currently authorized verified follower snapshot.</p>}
                    <div className="row mt-1">
                      <button className="btn btn-ghost btn-sm" disabled={selected.length >= 3 && !selected.includes(profile.id)} onClick={() => toggleCompare(profile.id)}>
                        {selected.includes(profile.id) ? 'Remove comparison' : 'Compare'}
                      </button>
                      <button className="btn btn-ghost btn-sm" disabled={busy === profile.id} onClick={() => void toggleShortlist(profile)}>
                        {profile.is_shortlisted ? 'Remove shortlist' : 'Shortlist'}
                      </button>
                      <button className="btn btn-ghost btn-sm" disabled={busy === `analytics:${profile.id}`} onClick={() => void loadAnalytics(profile)}>Shared analytics</button>
                      <button className="btn btn-primary btn-sm" disabled={busy === `invite:${profile.id}` || !campaignId} onClick={() => void invite(profile)}>Invite</button>
                    </div>
                    {analytics[profile.id] ? (
                      <div className="notice mt-1">
                        {renderAnalytics(profile.id)}
                      </div>
                    ) : null}
                  </article>
                ))}
              </div>
            ) : <EmptyState title="No creators match these filters" />}
          </section>

          {compareProfiles.length ? (
            <section className="card mb-2">
              <div className="row-between"><h2>Compare selected creators</h2><button className="btn btn-ghost btn-sm" onClick={() => setSelected([])}>Clear comparison</button></div>
              <div className="grid-2">
                {compareProfiles.map((profile) => (
                  <article className="card" key={profile.id}>
                    <h3>{profile.display_name} <span className="small muted">@{profile.username}</span></h3>
                    <p>{profile.category} · {profile.location}</p>
                    <p>{profile.platforms.map((platform) => platform.platform).join(', ') || 'No platforms listed'}</p>
                    <p>Lowest listed rate: {platformRate(profile) === null ? 'Not listed' : formatINR(platformRate(profile) ?? 0)}</p>
                    <p>Verified Instagram followers: {profile.verified_followers?.toLocaleString() ?? 'Not available/shared'}</p>
                    <Link to={`/brand/creators/${profile.id}`}>Open profile</Link>
                  </article>
                ))}
              </div>
            </section>
          ) : null}
        </>
      ) : accounts.loading ? <PageLoader /> : null}
    </div>
  )
}
