import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ErrorNote } from '../../components/ui'
import { useAuth } from '../../lib/auth'
import { api } from '../../lib/api'

export default function BrandAuth({ initialMode = 'login' }: { initialMode?: 'login' | 'register' }) {
  const { user, seller, loginBrand, registerBrand, logout } = useAuth()
  const navigate = useNavigate()
  const [mode, setMode] = useState(initialMode)
  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    ownerName: '',
    brandName: '',
    businessType: 'brand',
    description: '',
    websiteUrl: '',
    city: '',
    registrationReference: '',
  })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  function update(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function createBrand() {
    await api.post('/brand/accounts', {
      name: form.brandName,
      business_type: form.businessType,
      website_url: form.websiteUrl,
      city: form.city,
      registration_reference: form.registrationReference,
      description: form.description,
    })
    navigate('/brand', { replace: true })
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (mode === 'login') {
        await loginBrand(form.email, form.password)
        navigate('/brand', { replace: true })
      } else {
        if (!user) {
          await registerBrand({
            email: form.email,
            password: form.password,
            name: form.ownerName,
            company_name: form.brandName,
            business_type: form.businessType,
            description: form.description,
            website_url: form.websiteUrl,
            city: form.city,
            registration_reference: form.registrationReference,
          })
          navigate('/brand', { replace: true })
          return
        }
        await createBrand()
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'The request could not be completed.')
    } finally {
      setBusy(false)
    }
  }

  async function linkSeller() {
    setError('')
    setBusy(true)
    try {
      await api.post('/brand/accounts/link-seller')
      navigate('/brand', { replace: true })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not connect the Seller workspace.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container section" style={{ maxWidth: 1040 }}>
      <div className="split">
        <div className="card card-lg">
          <div className="eyebrow">MinuteWay Brand Platform</div>
          <h1>{mode === 'login' ? 'Welcome back' : 'Set up your brand workspace'}</h1>
          <p className="muted">
            Advertise, discover creators and manage promotions from a dedicated workspace.
            Use your existing MinuteWay account when you already have one.
          </p>
          {user && mode === 'login' && (user.account_type === 'brand' || seller) ? (
            <div className="stack">
              <p>Signed in as <strong>{user.email}</strong>.</p>
              {seller ? (
                <button className="btn btn-primary" disabled={busy} onClick={() => void linkSeller()}>
                  Connect my existing Seller business
                </button>
              ) : null}
              <Link className="btn btn-ghost" to="/brand">Open Brand workspace</Link>
              <button className="link" onClick={() => setMode('register')}>Register an external brand</button>
            </div>
          ) : user && mode === 'login' ? (
            <div className="stack">
              <p>You are signed in as {user.email}. Register a Brand workspace on this MinuteWay identity.</p>
              <button className="btn btn-primary" onClick={() => setMode('register')}>Set up a Brand workspace</button>
              <button className="btn btn-ghost" onClick={() => void logout().then(() => navigate('/brand/login', { replace: true }))}>Sign out to use another account</button>
            </div>
          ) : (
            <form className="stack" onSubmit={(event) => void submit(event)}>
              {mode === 'register' ? (
                <>
                  {!user ? (
                    <>
                      <label className="field">Your name<input required value={form.ownerName} onChange={(event) => update('ownerName', event.target.value)} /></label>
                      <label className="field">Email<input required type="email" value={form.email} onChange={(event) => update('email', event.target.value)} /></label>
                      <label className="field">Password<input required type="password" minLength={8} value={form.password} onChange={(event) => update('password', event.target.value)} /><span className="hint">At least 8 characters.</span></label>
                    </>
                  ) : null}
                  <label className="field">Business / brand name<input required minLength={2} value={form.brandName} onChange={(event) => update('brandName', event.target.value)} /></label>
                  <div className="grid-2">
                    <label className="field">Business type
                      <select value={form.businessType} onChange={(event) => update('businessType', event.target.value)}>
                        {['brand', 'manufacturer', 'distributor', 'retailer', 'agency', 'other'].map((value) => <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>)}
                      </select>
                    </label>
                    <label className="field">City<input maxLength={100} value={form.city} onChange={(event) => update('city', event.target.value)} /></label>
                  </div>
                  <label className="field">Business website (HTTPS)<input type="url" placeholder="https://example.com" value={form.websiteUrl} onChange={(event) => update('websiteUrl', event.target.value)} /></label>
                  <label className="field">Business details<textarea maxLength={5000} value={form.description} onChange={(event) => update('description', event.target.value)} /></label>
                  <label className="field">Business registration reference<input required maxLength={120} value={form.registrationReference} onChange={(event) => update('registrationReference', event.target.value)} /><span className="hint">Required for admin verification. Your profile remains private until approved.</span></label>
                </>
              ) : (
                <>
                  <label className="field">Email<input required type="email" value={form.email} onChange={(event) => update('email', event.target.value)} /></label>
                  <label className="field">Password<input required type="password" value={form.password} onChange={(event) => update('password', event.target.value)} /></label>
                </>
              )}
              <ErrorNote message={error} />
              <button className="btn btn-primary btn-block" disabled={busy} type="submit">
                {busy ? 'Please wait…' : mode === 'login' ? 'Sign in to Brand Platform' : 'Create Brand workspace'}
              </button>
              <div className="small muted center">
                {mode === 'login' ? (
                  <>Need a brand workspace? <button type="button" className="link" onClick={() => setMode('register')}>Register your business</button></>
                ) : (
                  <>Already have a MinuteWay account? <button type="button" className="link" onClick={() => setMode('login')}>Sign in first</button></>
                )}
              </div>
              {mode === 'login' ? <Link className="link center" to="/auth/recover">Forgot password?</Link> : null}
            </form>
          )}
        </div>
        <div className="card card-dark card-lg">
          <div className="eyebrow" style={{ color: '#ffb27a' }}>One connected ecosystem</div>
          <h2 style={{ color: 'white' }}>Advertise without creating a second commerce identity.</h2>
          <div className="stack mt-2">
            <div><strong style={{ color: 'white' }}>Seller-connected brands</strong><div className="small" style={{ color: '#cbd5e1' }}>Select the existing business, store and products; campaigns remain visible in both workspaces.</div></div>
            <div><strong style={{ color: 'white' }}>External businesses</strong><div className="small" style={{ color: '#cbd5e1' }}>Create a verified Brand profile without opening a Seller account.</div></div>
            <div><strong style={{ color: 'white' }}>Reviewed advertising</strong><div className="small" style={{ color: '#cbd5e1' }}>Campaigns need Brand verification and platform review before they can run.</div></div>
          </div>
          <Link className="btn btn-ghost mt-2" to="/auth">Seller and customer login</Link>
        </div>
      </div>
    </div>
  )
}
