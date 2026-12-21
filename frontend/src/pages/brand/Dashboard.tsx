import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { formatINR } from '../../lib/format'
import type { BrandAccount, BrandCampaign, CollaborationRecord } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function BrandDashboard() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const selectedBrandId = accounts.data?.[0]?.id || ''
  const analytics = useApi<{
    campaigns_total: number
    active_campaigns: number
    applications_total: number
    invitations_total: number
    active_collaborations: number
    completed_collaborations: number
    pending_deliverables: number
    approved_deliverables: number
  }>(selectedBrandId ? `/brand/analytics?brand_account_id=${selectedBrandId}` : null, [selectedBrandId])
  const campaigns = useApi<BrandCampaign[]>(selectedBrandId ? `/brand/campaigns?brand_account_id=${selectedBrandId}` : null, [selectedBrandId])
  const collaborations = useApi<CollaborationRecord[]>(selectedBrandId ? `/brand/collaborations?brand_account_id=${selectedBrandId}` : null, [selectedBrandId])
  const account = accounts.data?.[0]

  return (
    <div className="container section">
      <div className="page-head">
        <div>
          <div className="eyebrow">MinuteWay Brand</div>
          <h1>{account ? `Good to see you, ${account.name}` : 'Brand growth overview'}</h1>
          <p>Campaigns, creators and collaboration activity from your verified Brand workspace.</p>
        </div>
        <Link className="btn btn-primary" to="/brand/campaigns">Create campaign</Link>
      </div>
      <ErrorNote message={accounts.error || analytics.error || campaigns.error || collaborations.error} />

      {accounts.loading || analytics.loading ? <PageLoader /> : analytics.data ? (
        <div className="grid-4 mb-2">
          <div className="card"><span className="small muted">Total campaigns</span><strong className="metric">{analytics.data.campaigns_total}</strong></div>
          <div className="card"><span className="small muted">Active campaigns</span><strong className="metric">{analytics.data.active_campaigns}</strong></div>
          <div className="card"><span className="small muted">Applications / invitations</span><strong className="metric">{analytics.data.applications_total} / {analytics.data.invitations_total}</strong></div>
          <div className="card"><span className="small muted">Collaborations</span><strong className="metric">{analytics.data.active_collaborations} active</strong></div>
        </div>
      ) : null}

      {analytics.data ? (
        <div className="grid-3 mb-2">
          <div className="card"><span className="small muted">Deliverables awaiting review</span><strong className="metric">{analytics.data.pending_deliverables}</strong></div>
          <div className="card"><span className="small muted">Approved deliverables</span><strong className="metric">{analytics.data.approved_deliverables}</strong></div>
          <div className="card"><span className="small muted">Completed collaborations</span><strong className="metric">{analytics.data.completed_collaborations}</strong></div>
        </div>
      ) : null}

      <div className="grid-2">
        <div className="card">
          <div className="row-between"><h2>Recent campaigns</h2><Link className="small" to="/brand/campaigns">View all</Link></div>
          {campaigns.loading ? <PageLoader /> : campaigns.data?.length ? (
            <div className="stack">
              {campaigns.data.slice(0, 5).map((campaign) => (
                <div className="row-between" key={campaign.id}>
                  <div><strong>{campaign.title}</strong><div className="small muted">{campaign.application_count} creator requests</div></div>
                  <div className="text-right"><StatusBadge status={campaign.status} /><div className="small muted">{formatINR(campaign.budget_paise)} advertising</div></div>
                </div>
              ))}
            </div>
          ) : <EmptyState title="No campaigns yet" />}
        </div>
        <div className="card">
          <div className="row-between"><h2>Collaboration activity</h2><Link className="small" to="/brand/campaigns">Manage</Link></div>
          {collaborations.loading ? <PageLoader /> : collaborations.data?.length ? (
            <div className="stack">
              {collaborations.data.slice(0, 5).map((row) => (
                <div className="row-between" key={row.id}>
                  <div><strong>{row.creator_name || 'Creator'}</strong><div className="small muted">{row.campaign_title}</div></div>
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
