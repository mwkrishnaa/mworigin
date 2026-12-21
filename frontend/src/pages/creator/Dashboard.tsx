import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { formatINR } from '../../lib/format'
import type { BrandCampaign, CollaborationRecord, CreatorProfile } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function CreatorDashboard() {
  const profile = useApi<CreatorProfile | null>('/creator/profile')
  const campaigns = useApi<BrandCampaign[]>(profile.data?.id ? '/creator/campaigns' : null, [profile.data?.id])
  const collaborations = useApi<CollaborationRecord[]>(profile.data?.id ? '/creator/collaborations' : null, [profile.data?.id])

  const active = collaborations.data?.filter((row) => row.status === 'active').length ?? 0
  const invitations = collaborations.data?.filter((row) => row.status === 'invited').length ?? 0
  const applications = collaborations.data?.filter((row) => row.request_type === 'application').length ?? 0
  const pendingDeliverables = collaborations.data?.flatMap((row) => row.deliverables).filter((item) => item.status === 'pending').length ?? 0
  const approvedDeliverables = collaborations.data?.flatMap((row) => row.deliverables).filter((item) => item.status === 'approved').length ?? 0
  const earnings = collaborations.data?.reduce((total, row) => total + (row.agreed_amount_paise ?? 0), 0) ?? 0
  const pendingPayments = collaborations.data?.filter((row) => row.payment_status !== 'recorded_paid').length ?? 0

  const profileFields = profile.data ? [
    profile.data.display_name,
    profile.data.bio,
    profile.data.category,
    profile.data.location,
    profile.data.portfolio_url,
  ].filter((value) => Boolean(value?.trim())).length : 0
  const completion = profile.data ? Math.round(profileFields / 5 * 100) : 0

  return (
    <div className="container section">
      <div className="page-head">
        <div>
          <div className="eyebrow">MinuteWay Creator</div>
          <h1>{profile.data ? `Welcome back, ${profile.data.display_name}` : 'Creator business overview'}</h1>
          <p>Manage opportunities, collaborations and earnings from one Creator Studio.</p>
        </div>
        <Link className="btn btn-primary" to="/creator/collaborations">Open collaborations</Link>
      </div>
      <ErrorNote message={profile.error || campaigns.error || collaborations.error} />

      {profile.loading ? <PageLoader /> : (
        <div className="grid-4 mb-2">
          <div className="card"><span className="small muted">Profile completion</span><strong className="metric">{completion}%</strong></div>
          <div className="card"><span className="small muted">Discovery</span><strong className="metric">{profile.data?.is_discoverable ? 'Visible' : 'Hidden'}</strong></div>
          <div className="card"><span className="small muted">Active collaborations</span><strong className="metric">{active}</strong></div>
          <div className="card"><span className="small muted">New invitations</span><strong className="metric">{invitations}</strong></div>
        </div>
      )}

      <div className="grid-4 mb-2">
        <div className="card"><span className="small muted">Applications</span><strong className="metric">{applications}</strong></div>
        <div className="card"><span className="small muted">Awaiting deliverable review</span><strong className="metric">{pendingDeliverables}</strong></div>
        <div className="card"><span className="small muted">Approved deliverables</span><strong className="metric">{approvedDeliverables}</strong></div>
        <div className="card"><span className="small muted">Recorded agreement value</span><strong className="metric">{formatINR(earnings)}</strong><div className="small muted">{pendingPayments} pending payment state(s)</div></div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="row-between"><h2>Recommended opportunities</h2><Link className="small" to="/creator/collaborations">View all campaigns</Link></div>
          {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
            <div className="stack">
              {campaigns.data.slice(0, 5).map((campaign) => (
                <div className="row-between" key={campaign.id}>
                  <div><strong>{campaign.title}</strong><div className="small muted">{campaign.business_name} · {campaign.target_city || 'All locations'}</div></div>
                  <StatusBadge status={campaign.status} />
                </div>
              ))}
            </div>
          ) : <EmptyState title="No open campaigns match right now" />}
        </div>
        <div className="card">
          <div className="row-between"><h2>Recent collaborations</h2><Link className="small" to="/creator/collaborations">Manage</Link></div>
          {collaborations.loading ? <PageLoader /> : collaborations.data?.length ? (
            <div className="stack">
              {collaborations.data.slice(0, 5).map((row) => (
                <div className="row-between" key={row.id}>
                  <div><strong>{row.campaign_title}</strong><div className="small muted">{row.business_name}</div></div>
                  <StatusBadge status={row.status} />
                </div>
              ))}
            </div>
          ) : <EmptyState title="No collaboration activity yet" />}
        </div>
      </div>
    </div>
  )
}
