import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { ErrorNote } from '../../components/ui'
import { useAuth } from '../../lib/auth'

export default function CreatorAuth({ initialMode = 'login' }: { initialMode?: 'login' | 'register' }) {
  const { user, loginCreator, registerCreator, logout } = useAuth()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [mode, setMode] = useState(initialMode)
  const [form, setForm] = useState({
    name: '', username: '', email: '', password: '', category: '', location: '', portfolio_url: '', bio: '',
    platform: 'instagram', platform_url: '',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (mode === 'login') {
        await loginCreator(form.email, form.password)
      } else {
        await registerCreator({
          email: form.email,
          password: form.password,
          name: form.name,
          username: form.username,
          category: form.category,
          location: form.location,
          portfolio_url: form.portfolio_url,
          bio: form.bio,
          platforms: form.platform_url ? [{ platform: form.platform, url: form.platform_url }] : [],
        })
      }
      const requested = params.get('next') || ''
      navigate(requested.startsWith('/') && !requested.startsWith('//') ? requested : '/creator', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not complete Creator Platform sign in.')
    } finally {
      setBusy(false)
    }
  }

  if (user) {
    return (
      <div className="container section" style={{ maxWidth: 680 }}>
        <div className="card card-lg">
          <div className="eyebrow">MinuteWay Creator Platform</div>
          <h1>{user.account_type === 'creator' ? 'Creator account signed in' : 'Switch to your Creator account'}</h1>
          <p className="muted">{user.account_type === 'creator'
            ? 'Continue to your Creator workspace.'
            : `You are signed in as ${user.email}. Brand, Creator and buyer accounts have separate workspace access.`}</p>
          <div className="row">
            {user.account_type === 'creator' ? <Link className="btn btn-primary" to="/creator">Open Creator workspace</Link> : null}
            <button className="btn btn-ghost" onClick={() => void logout().then(() => navigate('/creator/login', { replace: true }))}>Sign out to continue</button>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="container section" style={{ maxWidth: 900 }}>
      <div className="split">
        <div className="card card-lg">
          <div className="eyebrow">MinuteWay Creator Platform</div>
          <h1>{mode === 'login' ? 'Creator sign in' : 'Join as a creator'}</h1>
          <p className="muted">A dedicated creator workspace using the same MinuteWay identity system.</p>
          <form className="stack" onSubmit={(event) => void submit(event)}>
            {mode === 'register' ? (
              <>
                <label className="field">Your name
                  <input required minLength={2} maxLength={120} value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} />
                </label>
                <label className="field">Creator username
                  <input required minLength={3} maxLength={32} pattern="[A-Za-z0-9._-]+" value={form.username} onChange={(event) => setForm({ ...form, username: event.target.value })} />
                </label>
                <div className="grid-2">
                  <label className="field">Category / niche
                    <input required minLength={2} maxLength={120} value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} />
                  </label>
                  <label className="field">City
                    <input maxLength={100} value={form.location} onChange={(event) => setForm({ ...form, location: event.target.value })} />
                  </label>
                </div>
                <label className="field">Portfolio URL (HTTPS)
                  <input type="url" value={form.portfolio_url} onChange={(event) => setForm({ ...form, portfolio_url: event.target.value })} />
                </label>
                <div className="grid-2">
                  <label className="field">Social platform
                    <select value={form.platform} onChange={(event) => setForm({ ...form, platform: event.target.value })}>
                      {['instagram', 'youtube', 'tiktok', 'facebook', 'other'].map((value) => <option key={value}>{value}</option>)}
                    </select>
                  </label>
                  <label className="field">Public social profile URL (HTTPS)
                    <input type="url" value={form.platform_url} onChange={(event) => setForm({ ...form, platform_url: event.target.value })} />
                  </label>
                </div>
                <label className="field">Bio
                  <textarea maxLength={3000} value={form.bio} onChange={(event) => setForm({ ...form, bio: event.target.value })} />
                </label>
              </>
            ) : null}
            <label className="field">Email
              <input required type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
            </label>
            <label className="field">Password
              <input required type="password" minLength={mode === 'register' ? 8 : undefined} value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} />
            </label>
            <ErrorNote message={error} />
            <button className="btn btn-primary btn-block" disabled={busy}>
              {busy ? 'Please wait…' : mode === 'login' ? 'Sign in to Creator Platform' : 'Create Creator account'}
            </button>
            <div className="small muted center">
              {mode === 'login' ? <>New creator? <button type="button" className="link" onClick={() => setMode('register')}>Create an account</button></> : <>Already have an account? <button type="button" className="link" onClick={() => setMode('login')}>Sign in</button></>}
            </div>
            {mode === 'login' ? <Link className="link center" to="/auth/recover">Forgot password?</Link> : null}
          </form>
        </div>
        <div className="card card-dark card-lg">
          <h2 style={{ color: 'white' }}>Create with a clear record of what is real.</h2>
          <div className="stack mt-2">
            <p className="small" style={{ color: '#cbd5e1' }}>Build a profile, add portfolio links, submit posts, Reels and Stories for review, and manage brand collaborations.</p>
            <p className="small" style={{ color: '#cbd5e1' }}>Follower information remains self-reported unless a supported official connection verifies it. No Instagram account is connected unless OAuth is actually completed.</p>
            <Link className="btn btn-ghost" to="/auth">MinuteWay account sign in</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
