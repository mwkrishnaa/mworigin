import { useState } from 'react'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api } from '../../lib/api'
import type { BrandAccount, BrandMembership, BrandMembershipInvitation } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function BrandTeam() {
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const invitations = useApi<BrandMembershipInvitation[]>('/brand/memberships/invitations')
  const [brandAccountId, setBrandAccountId] = useState('')
  const selectedBrandId = brandAccountId || accounts.data?.[0]?.id || ''
  const members = useApi<BrandMembership[]>(selectedBrandId ? `/brand/accounts/${selectedBrandId}/members` : null, [selectedBrandId])
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('viewer')
  const [busy, setBusy] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [message, setMessage] = useState('')

  async function runAction(key: string, action: () => Promise<unknown>) {
    setBusy(key)
    setErrorMessage('')
    setMessage('')
    try {
      await action()
      setMessage('Updated successfully.')
      await Promise.all([members.reload(), invitations.reload(), accounts.reload()])
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'The action could not be completed.')
    } finally {
      setBusy('')
    }
  }

  const inviteMember = async (event: React.FormEvent) => {
    event.preventDefault()
    await runAction('invite', async () => {
      await api.post(`/brand/accounts/${selectedBrandId}/members`, { email, role })
      setEmail('')
    })
  }

  async function updateMember(member: BrandMembership, nextRole: string, nextStatus?: string) {
    await runAction(member.id, () => api.patch(
      `/brand/accounts/${selectedBrandId}/members/${member.id}`,
      { role: nextRole || null, status: nextStatus || null },
    ))
  }

  return (
    <div className="container section">
      <div className="page-head">
        <div><h1>Brand team</h1><p>Invite MinuteWay users and control workspace roles.</p></div>
      </div>
      <ErrorNote message={errorMessage || accounts.error || members.error || invitations.error} />
      {message ? <div className="alert alert-info mb-2">{message}</div> : null}

      {invitations.data?.length ? (
        <div className="card mb-2">
          <h2>Pending workspace invitations</h2>
          <div className="stack">
            {invitations.data.map((invitation) => (
              <div className="row-between" key={invitation.id}>
                <div><strong>{invitation.brand_name}</strong><div className="small muted">Role: {invitation.role}</div></div>
                <div className="row">
                  <button className="btn btn-primary btn-sm" disabled={busy === invitation.id} onClick={() => void runAction(invitation.id, () => api.post(`/brand/memberships/${invitation.id}/accept`))}>Accept</button>
                  <button className="btn btn-ghost btn-sm" disabled={busy === invitation.id} onClick={() => void runAction(invitation.id, () => api.post(`/brand/memberships/${invitation.id}/decline`))}>Decline</button>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {accounts.loading ? <PageLoader /> : accounts.data?.length ? (
        <>
          <div className="card mb-2">
            <label className="field">Brand workspace
              <select value={selectedBrandId} onChange={(event) => setBrandAccountId(event.target.value)}>
                {accounts.data.map((account) => <option key={account.id} value={account.id}>{account.name}</option>)}
              </select>
            </label>
          </div>

          <div className="card mb-2">
            <h2>Invite a team member</h2>
            <p className="small muted">The person must already have a MinuteWay account. Invitations are delivered in the workspace notification panel.</p>
            <form className="row" onSubmit={inviteMember}>
              <input required type="email" placeholder="name@example.com" value={email} onChange={(event) => setEmail(event.target.value)} />
              <select value={role} onChange={(event) => setRole(event.target.value)}>
                <option value="admin">Admin</option>
                <option value="campaign_manager">Campaign manager</option>
                <option value="creator_manager">Creator manager</option>
                <option value="finance">Finance</option>
                <option value="analyst">Analyst</option>
                <option value="viewer">Viewer</option>
              </select>
              <button className="btn btn-primary" disabled={!selectedBrandId || busy === 'invite'}>Send invitation</button>
            </form>
          </div>

          <div className="card">
            <h2>Members</h2>
            {members.loading ? <PageLoader /> : members.data?.length ? (
              <div className="stack">
                {members.data.map((member) => (
                  <div className="row-between" key={member.id}>
                    <div><strong>{member.name || member.email}</strong><div className="small muted">{member.email}</div></div>
                    <div className="row">
                      <StatusBadge status={member.status} />
                      {member.role !== 'owner' ? (
                        <>
                          <select
                            aria-label={`Role for ${member.name || member.email}`}
                            value={member.role}
                            disabled={busy === member.id}
                            onChange={(event) => void updateMember(member, event.target.value)}
                          >
                            <option value="admin">Admin</option>
                            <option value="campaign_manager">Campaign manager</option>
                            <option value="creator_manager">Creator manager</option>
                            <option value="finance">Finance</option>
                            <option value="analyst">Analyst</option>
                            <option value="viewer">Viewer</option>
                          </select>
                          {member.status === 'active' ? (
                            <button className="btn btn-ghost btn-sm" disabled={busy === member.id} onClick={() => void updateMember(member, member.role, 'revoked')}>Revoke</button>
                          ) : null}
                        </>
                      ) : <span className="small">Owner</span>}
                    </div>
                  </div>
                ))}
              </div>
            ) : <EmptyState title="No team members yet" />}
          </div>
        </>
      ) : <EmptyState title="No Brand workspace is available" />}
    </div>
  )
}
