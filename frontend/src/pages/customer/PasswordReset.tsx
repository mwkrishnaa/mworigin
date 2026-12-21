import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ErrorNote } from '../../components/ui'
import { api } from '../../lib/api'

export default function PasswordReset({ confirm = false }: { confirm?: boolean }) {
  const [params] = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  async function submit(event: React.FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const result = confirm
        ? await api.post<{ message: string }>('/auth/password-reset/confirm', {
          token: params.get('token') ?? '',
          new_password: password,
        })
        : await api.post<{ message: string }>('/auth/password-reset/request', { email })
      setMessage(result.message)
      setPassword('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Password recovery could not be completed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="container section" style={{ maxWidth: 560 }}>
      <div className="card card-lg">
        <div className="eyebrow">MinuteWay account security</div>
        <h1>{confirm ? 'Choose a new password' : 'Recover your password'}</h1>
        <p className="muted">{confirm
          ? 'Reset links expire after 30 minutes and can only be used once.'
          : 'We will email a single-use reset link if the account is registered.'}</p>
        <form className="stack" onSubmit={(event) => void submit(event)}>
          {confirm ? (
            <label className="field">New password
              <input required type="password" minLength={8} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} />
            </label>
          ) : (
            <label className="field">Email
              <input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} />
            </label>
          )}
          <ErrorNote message={error} />
          {message ? <div className="alert alert-info" role="status">{message}</div> : null}
          <button className="btn btn-primary" disabled={busy || (confirm && !params.get('token'))}>
            {busy ? 'Please wait…' : confirm ? 'Update password' : 'Send reset link'}
          </button>
        </form>
        <Link className="link mt-2" to="/auth">Return to sign in</Link>
      </div>
    </div>
  )
}
