import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ErrorNote } from '../../components/ui'
import { api } from '../../lib/api'
import type { CreatorProfile } from '../../lib/types'

export default function CreatorOnboarding() {
  const navigate = useNavigate()
  const [platforms, setPlatforms] = useState<CreatorProfile['platforms']>([])
  const [form, setForm] = useState({
    display_name: '', username: '', category: '', bio: '', location: '', state: '', country: 'India',
    phone: '', languages: '', interests: '', portfolio_url: '', website_url: '', availability: 'available',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    void api.get<CreatorProfile | null>('/creator/profile').then((profile) => {
      if (!profile) return
      setPlatforms(profile.platforms ?? [])
      setForm({
        display_name: profile.display_name,
        username: profile.username,
        category: profile.category,
        bio: profile.bio,
        location: profile.location,
        state: profile.state ?? '',
        country: profile.country ?? 'India',
        phone: profile.phone ?? '',
        languages: (profile.languages ?? []).join(', '),
        interests: (profile.interests ?? []).join(', '),
        portfolio_url: profile.portfolio_url,
        website_url: profile.website_url ?? '',
        availability: profile.availability ?? 'available',
      })
    }).catch(() => undefined)
  }, [])

  const complete = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await api.put('/creator/profile', {
        ...form,
        languages: form.languages.split(',').map((item) => item.trim()).filter(Boolean),
        interests: form.interests.split(',').map((item) => item.trim()).filter(Boolean),
        platforms,
        is_discoverable: true,
        onboarding_completed: true,
      })
      navigate('/creator/dashboard', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not complete Creator onboarding.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container section">
      <div className="page-head">
        <div><div className="eyebrow">MinuteWay Creator</div><h1>Build your creator profile</h1><p>Add the real information brands need to evaluate and collaborate with you.</p></div>
      </div>
      <div className="card card-lg">
        <form className="stack" onSubmit={complete}>
          <div className="grid-2">
            <label className="field">Full name<input required value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} /></label>
            <label className="field">Username<input required pattern="[A-Za-z0-9._-]+" value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} /></label>
            <label className="field">Category / niche<input required value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} /></label>
            <label className="field">Phone<input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} /></label>
            <label className="field">City<input value={form.location} onChange={(event) => setForm({ ...form, location: event.target.value })} /></label>
            <label className="field">State<input value={form.state} onChange={(event) => setForm({ ...form, state: event.target.value })} /></label>
            <label className="field">Country<input value={form.country} onChange={(event) => setForm({ ...form, country: event.target.value })} /></label>
            <label className="field">Availability<select value={form.availability} onChange={(event) => setForm({ ...form, availability: event.target.value })}><option value="available">Available</option><option value="limited">Limited availability</option><option value="unavailable">Unavailable</option></select></label>
            <label className="field">Languages<input placeholder="English, Telugu" value={form.languages} onChange={(event) => setForm({ ...form, languages: event.target.value })} /></label>
            <label className="field">Interests<input placeholder="Toys, parenting, food" value={form.interests} onChange={(event) => setForm({ ...form, interests: event.target.value })} /></label>
            <label className="field">Portfolio URL<input type="url" value={form.portfolio_url} onChange={(event) => setForm({ ...form, portfolio_url: event.target.value })} /></label>
            <label className="field">Website<input type="url" value={form.website_url} onChange={(event) => setForm({ ...form, website_url: event.target.value })} /></label>
          </div>
          <label className="field">Bio<textarea value={form.bio} onChange={(event) => setForm({ ...form, bio: event.target.value })} /></label>
          <ErrorNote message={error} />
          <button className="btn btn-primary" disabled={busy}>{busy ? 'Saving…' : 'Complete Creator setup'}</button>
        </form>
      </div>
    </div>
  )
}
