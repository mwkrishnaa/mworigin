import { useState } from 'react'
import { Link } from 'react-router-dom'
import { EmptyState, ErrorNote, PageLoader, StatusBadge } from '../../components/ui'
import { api } from '../../lib/api'
import { formatDate, formatINR } from '../../lib/format'
import type { IntegrationLead, Page, Enquiry, Order } from '../../lib/types'
import { useApi } from '../../lib/useApi'

const LEAD_STATUSES = ['new', 'contacted', 'qualified', 'closed', 'spam']

export const SELLER_WORKSPACE_ROUTES = [
  '/seller',
  '/seller/crm',
  '/seller/leads',
  '/brand',
  '/seller/products',
  '/seller/orders',
  '/seller/shipping',
  '/seller/marketing',
  '/seller/ai',
  '/seller/analytics',
  '/seller/integrations',
  '/seller/settings',
] as const

export function SellerCrm() {
  const enquiries = useApi<Page<Enquiry>>('/seller/enquiries?page_size=50')
  const instagramConnection = useApi<{
    id: string
    instagram_account_id: string
    page_id: string
    username: string
    status: string
  }>('/seller/crm/instagram/connection')
  const instagramConversations = useApi<{
    id: string
    participant_name: string
    participant_external_id: string
    unread_count: number
    last_message_at: string | null
    messages: { id: string; direction: string; body: string; created_at: string }[]
  }[]>('/seller/crm/instagram/conversations')
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const filtered = (enquiries.data?.items ?? []).filter((row) => {
    const matchesStatus = !status || row.status === status
    const needle = q.toLowerCase()
    const matchesText = !needle || `${row.number} ${row.contact_name} ${row.contact_email} ${row.contact_phone}`.toLowerCase().includes(needle)
    return matchesStatus && matchesText
  })
  const [activeConversation, setActiveConversation] = useState('')
  const [reply, setReply] = useState('')
  const [instagramError, setInstagramError] = useState('')
  const [instagramBusy, setInstagramBusy] = useState(false)
  const [instagramForm, setInstagramForm] = useState({
    instagram_account_id: '',
    page_id: '',
    username: '',
    access_token: '',
  })

  async function saveInstagramConnection(event: React.FormEvent) {
    event.preventDefault()
    setInstagramBusy(true)
    setInstagramError('')
    try {
      await api.post('/seller/crm/instagram/connection', instagramForm)
      setInstagramForm((current) => ({ ...current, access_token: '' }))
      await instagramConnection.reload()
    } catch (reason) {
      setInstagramError(reason instanceof Error ? reason.message : 'Could not save Instagram connection.')
    } finally {
      setInstagramBusy(false)
    }
  }

  async function sendInstagramReply(event: React.FormEvent) {
    event.preventDefault()
    if (!activeConversation || !reply.trim()) return
    setInstagramBusy(true)
    setInstagramError('')
    try {
      await api.post(`/seller/crm/instagram/conversations/${activeConversation}/messages`, { body: reply.trim() })
      setReply('')
      await instagramConversations.reload()
    } catch (reason) {
      setInstagramError(reason instanceof Error ? reason.message : 'Could not send Instagram reply.')
    } finally {
      setInstagramBusy(false)
    }
  }
  return (
    <div className="studio-page">
      <div className="page-head">
        <div><div className="eyebrow">Seller CRM</div><h1>Inbox & CRM</h1><p>Enquiries and conversations currently captured through MinuteWay.</p></div>
      </div>
      <div className="studio-toolbar">
        <input className="studio-search" value={q} onChange={(event) => setQ(event.target.value)} placeholder="Search buyer, phone or enquiry" />
        <select value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All statuses</option>
          {['delivered_to_seller', 'viewed', 'contacted', 'quotation_sent', 'negotiation', 'converted_externally', 'closed', 'spam'].map((value) => (
            <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>
          ))}
        </select>
      </div>
      <div className="grid-2 mb-2">
        <div className="card">
          <div className="row-between">
            <h2>Instagram Inbox</h2>
            <StatusBadge status={instagramConnection.data?.status ?? 'pending_credentials'} />
          </div>
          {instagramConnection.data?.status === 'connected' ? (
            <p className="small muted">Connected account: @{instagramConnection.data.username || instagramConnection.data.instagram_account_id}</p>
          ) : (
            <form className="stack" onSubmit={saveInstagramConnection}>
              <label className="field">Instagram account ID<input value={instagramForm.instagram_account_id} onChange={(event) => setInstagramForm({ ...instagramForm, instagram_account_id: event.target.value })} /></label>
              <label className="field">Facebook Page ID (optional)<input value={instagramForm.page_id} onChange={(event) => setInstagramForm({ ...instagramForm, page_id: event.target.value })} /></label>
              <label className="field">Username<input value={instagramForm.username} onChange={(event) => setInstagramForm({ ...instagramForm, username: event.target.value })} /></label>
              <label className="field">Long-lived access token<input type="password" value={instagramForm.access_token} onChange={(event) => setInstagramForm({ ...instagramForm, access_token: event.target.value })} /><span className="hint">Stored encrypted through configured KMS; never returned by the API.</span></label>
              <button className="btn btn-primary" disabled={instagramBusy || !instagramForm.instagram_account_id || !instagramForm.access_token}>{instagramBusy ? 'Connecting…' : 'Connect Instagram inbox'}</button>
            </form>
          )}
        </div>
        <div className="card">
          <h2>Instagram conversations</h2>
          {instagramConversations.loading ? <PageLoader /> : instagramConversations.data?.length ? (
            <div className="stack">
              {instagramConversations.data.map((conversation) => (
                <button
                  type="button"
                  className={`studio-choice ${activeConversation === conversation.id ? 'selected' : ''}`}
                  key={conversation.id}
                  onClick={() => setActiveConversation(conversation.id)}
                >
                  <strong>{conversation.participant_name || conversation.participant_external_id}</strong>
                  <span>{conversation.unread_count} unread · {conversation.last_message_at ? formatDate(conversation.last_message_at) : 'No recent message'}</span>
                </button>
              ))}
            </div>
          ) : <EmptyState title="No Instagram conversations" />}
        </div>
      </div>
      {activeConversation ? (
        <div className="card mb-2">
          <h2>Conversation</h2>
          {(() => {
            const conversation = instagramConversations.data?.find((item) => item.id === activeConversation)
            if (!conversation) return null
            return (
              <div className="stack">
                <div className="chat">
                  {conversation.messages.map((message) => (
                    <div className={`chat-bubble ${message.direction === 'outbound' ? 'mine' : ''}`} key={message.id}>
                      <div>{message.body || '[attachment]'}</div>
                      <div className="chat-meta">{message.direction} · {formatDate(message.created_at)}</div>
                    </div>
                  ))}
                </div>
                <form className="row" onSubmit={sendInstagramReply}>
                  <input className="grow" value={reply} onChange={(event) => setReply(event.target.value)} placeholder="Reply to this Instagram customer" />
                  <button className="btn btn-primary" disabled={instagramBusy || !reply.trim()}>{instagramBusy ? 'Sending…' : 'Send'}</button>
                </form>
              </div>
            )
          })()}
        </div>
      ) : null}
      <ErrorNote message={instagramError} />
      <ErrorNote message={enquiries.error} />
      {enquiries.loading ? <PageLoader /> : filtered.length ? (
        <div className="table-wrap">
          <table className="studio-table">
            <thead><tr><th>Enquiry</th><th>Customer</th><th>Items</th><th>Value</th><th>Stage</th><th>Received</th><th>Action</th></tr></thead>
            <tbody>
              {filtered.map((row) => (
                <tr key={row.id}>
                  <td><strong>{row.number}</strong><div className="small muted">Marketplace enquiry</div></td>
                  <td><strong>{row.contact_name}</strong><div className="small muted">{row.contact_phone || row.contact_email}</div></td>
                  <td>{row.item_count}</td>
                  <td>{formatINR(row.estimated_total_paise)}</td>
                  <td><StatusBadge status={row.status} /></td>
                  <td className="small">{formatDate(row.created_at)}</td>
                  <td><Link className="btn btn-ghost btn-sm" to={`/seller/enquiries/${row.id}`}>Open conversation</Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <EmptyState title="No enquiries match this view" />}
      <div className="alert alert-info mt-2">WhatsApp, Instagram and Facebook conversations require their provider webhook and messaging APIs.</div>
    </div>
  )
}

export function SellerLeads() {
  const leads = useApi<IntegrationLead[]>('/seller/integration-leads')
  const customers = useApi<{
    id: string
    name: string
    email: string
    phone: string
    company: string
    channel: string
    lead_status: string
  }[]>('/seller/crm/customers')
  const followups = useApi<{
    id: string
    customer_id: string
    title: string
    note: string
    due_at: string
    status: string
  }[]>('/seller/crm/follow-ups')
  const [status, setStatus] = useState('')
  const [customerId, setCustomerId] = useState('')
  const [followUpTitle, setFollowUpTitle] = useState('')
  const [followUpDue, setFollowUpDue] = useState('')
  const [busy, setBusy] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const filtered = (leads.data ?? []).filter((lead) => !status || lead.status === status)

  async function updateStatus(lead: IntegrationLead, next: string) {
    setBusy(lead.id)
    setError('')
    setNotice('')
    try {
      await api.patch(`/seller/integration-leads/${lead.id}`, { status: next })
      await leads.reload()
      setNotice(`Lead marked ${next.replaceAll('_', ' ')}.`)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update lead.')
    } finally {
      setBusy('')
    }
  }

  async function createFollowUp(event: React.FormEvent) {
    event.preventDefault()
    if (!customerId || !followUpTitle || !followUpDue) {
      setError('Choose a customer and enter a follow-up title and due time.')
      return
    }
    setBusy('follow-up')
    setError('')
    setNotice('')
    try {
      await api.post('/seller/crm/follow-ups', {
        customer_id: customerId,
        title: followUpTitle,
        due_at: new Date(followUpDue).toISOString(),
      })
      setFollowUpTitle('')
      setFollowUpDue('')
      await followups.reload()
      setNotice('Follow-up scheduled.')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not schedule follow-up.')
    } finally {
      setBusy('')
    }
  }

  async function completeFollowUp(id: string) {
    setBusy(id)
    setError('')
    try {
      await api.post(`/seller/crm/follow-ups/${id}/complete`)
      await followups.reload()
      setNotice('Follow-up completed.')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not complete follow-up.')
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="studio-page">
      <div className="page-head">
        <div><div className="eyebrow">Lead pipeline</div><h1>Customers & Leads</h1><p>Integration leads and future Customer 360 records.</p></div>
      </div>
      <div className="studio-toolbar">
        <select value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">All lead statuses</option>
          {LEAD_STATUSES.map((value) => <option key={value} value={value}>{value}</option>)}
        </select>
      </div>
      <div className="grid-2 mb-2">
        <div className="card">
          <h2>Customer 360 records</h2>
          {customers.loading ? <PageLoader /> : customers.data?.length ? (
            <div className="stack">
              {customers.data.slice(0, 8).map((customer) => (
                <div className="row-between" key={customer.id}>
                  <div><strong>{customer.name || customer.email || customer.phone}</strong><div className="small muted">{customer.channel} · {customer.company || 'Individual customer'}</div></div>
                  <StatusBadge status={customer.lead_status} />
                </div>
              ))}
            </div>
          ) : <EmptyState title="No linked customer records" />}
        </div>
        <form className="card stack" onSubmit={createFollowUp}>
          <h2>Schedule follow-up</h2>
          <label className="field">Customer
            <select value={customerId} onChange={(event) => setCustomerId(event.target.value)}>
              <option value="">Choose customer</option>
              {(customers.data ?? []).map((customer) => <option key={customer.id} value={customer.id}>{customer.name || customer.email || customer.phone}</option>)}
            </select>
          </label>
          <label className="field">Title<input value={followUpTitle} onChange={(event) => setFollowUpTitle(event.target.value)} maxLength={200} /></label>
          <label className="field">Due date and time<input type="datetime-local" value={followUpDue} onChange={(event) => setFollowUpDue(event.target.value)} /></label>
          <button className="btn btn-primary" disabled={busy === 'follow-up'}>{busy === 'follow-up' ? 'Scheduling…' : 'Schedule'}</button>
        </form>
      </div>
      {followups.data?.length ? (
        <div className="card mb-2">
          <h2>Follow-ups</h2>
          <div className="stack">{followups.data.map((followup) => (
            <div className="row-between" key={followup.id}>
              <div><strong>{followup.title}</strong><div className="small muted">Due {formatDate(followup.due_at)}</div></div>
              {followup.status === 'pending' ? <button className="btn btn-ghost btn-sm" disabled={busy === followup.id} onClick={() => void completeFollowUp(followup.id)}>Complete</button> : <StatusBadge status={followup.status} />}
            </div>
          ))}</div>
        </div>
      ) : null}
      {notice ? <div className="alert alert-success mb-2">{notice}</div> : null}
      <ErrorNote message={leads.error || customers.error || followups.error || error} />
      {leads.loading ? <PageLoader /> : filtered.length ? (
        <div className="table-wrap">
          <table className="studio-table">
            <thead><tr><th>Customer</th><th>Channel lead</th><th>Product</th><th>Status</th><th>Received</th><th>Action</th></tr></thead>
            <tbody>
              {filtered.map((lead) => (
                <tr key={lead.id}>
                  <td><strong>{lead.name || lead.email || lead.phone}</strong><div className="small muted">{lead.email || lead.phone}</div></td>
                  <td>{lead.company || 'Connected website'}<div className="small muted">{lead.external_id}</div></td>
                  <td>{lead.product_name || 'General enquiry'}</td>
                  <td><StatusBadge status={lead.status} /></td>
                  <td className="small">{formatDate(lead.created_at)}</td>
                  <td>
                    <select disabled={busy === lead.id} value={lead.status} onChange={(event) => void updateStatus(lead, event.target.value)}>
                      {LEAD_STATUSES.map((value) => <option key={value} value={value}>{value}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : <EmptyState title="No leads match this view" />}
      <div className="alert alert-warning mt-2">
        Customer 360 merging, follow-up tasks and support cases are not implemented as a unified CRM entity yet.
      </div>
    </div>
  )
}

export function SellerShipping() {
  const orders = useApi<Page<Order>>('/seller/orders?page_size=50')
  const rows = (orders.data?.items ?? []).filter((order) => ['confirmed', 'packed', 'shipped', 'delivered', 'returned', 'cancelled'].includes(order.status))
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Seller operations</div><h1>Shipping & Fulfilment</h1></div></div>
      <ErrorNote message={orders.error} />
      {orders.loading ? <PageLoader /> : rows.length ? (
        <div className="table-wrap">
          <table className="studio-table">
            <thead><tr><th>Order</th><th>Customer</th><th>Status</th><th>Courier</th><th>Tracking</th><th>Action</th></tr></thead>
            <tbody>{rows.map((order) => (
              <tr key={order.id}>
                <td><strong>{order.number}</strong><div className="small muted">{order.source}</div></td>
                <td>{order.customer_name}</td>
                <td><StatusBadge status={order.status} /></td>
                <td>{order.courier || 'Not assigned'}</td>
                <td>{order.tracking_number || 'No tracking'}</td>
                <td><Link className="btn btn-ghost btn-sm" to={`/seller/orders?order=${order.id}`}>Manage order</Link></td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <EmptyState title="No fulfilment orders" />}
      <div className="alert alert-warning mt-2">Courier booking, AWB generation, manifests, NDR and automated tracking synchronization require provider adapters.</div>
    </div>
  )
}

export function SellerAiAssistant() {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [sources, setSources] = useState<{ type: string; count: number }[]>([])
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function ask(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setAnswer('')
    setSources([])
    try {
      const result = await api.post<{ answer: string; sources: { type: string; count: number }[] }>(
        '/seller/crm/ai/query',
        { question },
      )
      setAnswer(result.answer)
      setSources(result.sources)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not query the business assistant.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Grounded business intelligence</div><h1>AI Business Assistant</h1></div></div>
      <div className="card">
        <form className="stack" onSubmit={ask}>
          <label className="field">Business question
            <textarea value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Which products need stock attention? How many open enquiries do I have?" />
          </label>
          <button className="btn btn-primary" disabled={busy || question.trim().length < 3}>{busy ? 'Analyzing…' : 'Ask MinuteWay'}</button>
        </form>
        <ErrorNote message={error} />
        {answer ? (
          <div className="alert alert-info mt-2">
            <strong>Answer</strong>
            <p className="mt-1 mb-0">{answer}</p>
            {sources.length ? <div className="small mt-1">Sources: {sources.map((source) => `${source.type} (${source.count})`).join(', ')}</div> : null}
          </div>
        ) : null}
      </div>
      <div className="alert alert-warning mt-2">This assistant is read-only. It cannot publish campaigns, change prices, confirm payments or perform refunds. Sensitive actions require separate human-approved workflows.</div>
    </div>
  )
}

export function SellerUnavailable({
  title,
  description,
  dependency,
}: {
  title: string
  description: string
  dependency: string
}) {
  return (
    <div className="studio-page">
      <div className="page-head"><div><div className="eyebrow">Seller Workspace</div><h1>{title}</h1></div></div>
      <div className="studio-unavailable card">
        <span className="studio-unavailable-icon">i</span>
        <div><strong>API dependency not available</strong><p>{description}</p><div className="small muted">Missing: {dependency}</div></div>
      </div>
    </div>
  )
}
