import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ErrorNote } from '../../components/ui'
import { api } from '../../lib/api'
import type { BrandAccount } from '../../lib/types'
import { useApi } from '../../lib/useApi'

export default function BrandOnboarding() {
  const navigate = useNavigate()
  const accounts = useApi<BrandAccount[]>('/brand/accounts')
  const existing = accounts.data?.[0]
  const [form, setForm] = useState({
    name: '', business_type: 'brand', category: '', city: '', state: '', country: 'India',
    phone: '', website_url: '', description: '', registration_reference: '',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    if (!existing) return
    setForm({
      name: existing.name,
      business_type: existing.business_type,
      category: existing.category ?? '',
      city: existing.city,
      state: existing.state ?? '',
      country: existing.country ?? 'India',
      phone: existing.phone ?? '',
      website_url: existing.website_url,
      description: existing.description,
      registration_reference: '',
    })
  }, [existing?.id])

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (existing) await api.patch(`/brand/accounts/${existing.id}`, { ...form, onboarding_completed: true })
      else await api.post('/brand/accounts', { ...form, onboarding_completed: true })
      navigate('/brand/dashboard', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not complete Brand onboarding.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container section">
      <div className="page-head">
        <div><div className="eyebrow">MinuteWay Brand</div><h1>Set up your business workspace</h1><p>Use one shared business record for campaigns and creator partnerships.</p></div>
      </div>
      <div className="card card-lg">
        <form className="stack" onSubmit={submit}>
          <div className="grid-2">
            <label className="field">Business name<input required minLength={2} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label>
            <label className="field">Business type<select value={form.business_type} onChange={(event) => setForm({ ...form, business_type: event.target.value })}>{['brand','manufacturer','distributor','retailer','agency','other'].map((value) => <option key={value}>{value}</option>)}</select></label>
            <label className="field">Category<input value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} /></label>
            <label className="field">Phone<input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} /></label>
            <label className="field">City<input value={form.city} onChange={(event) => setForm({ ...form, city: event.target.value })} /></label>
            <label className="field">State<input value={form.state} onChange={(event) => setForm({ ...form, state: event.target.value })} /></label>
            <label className="field">Country<input value={form.country} onChange={(event) => setForm({ ...form, country: event.target.value })} /></label>
            <label className="field">Website<input type="url" value={form.website_url} onChange={(event) => setForm({ ...form, website_url: event.target.value })} /></label>
          </div>
          <label className="field">Business description<textarea value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} /></label>
          <label className="field">Verification reference<input required value={form.registration_reference} onChange={(event) => setForm({ ...form, registration_reference: event.target.value })} /><span className="hint">Used by admin verification; no documents are falsely marked verified.</span></label>
          <ErrorNote message={error} />
          <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : 'Complete Brand setup'}</button>
        </form>
      </div>
    </div>
  )
}
