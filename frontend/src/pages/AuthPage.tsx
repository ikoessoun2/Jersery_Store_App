import { useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Shirt } from 'lucide-react'
import { api } from '@/api/api'
import type { Account } from '@/api/types'
import { Alert } from '@/components/Workspace'

type Mode = 'login' | 'reset' | 'verify' | 'reset-confirm' | 'verify-confirm'
const titles: Record<Mode, string> = {
  login: 'Administrator sign in', reset: 'Reset your password', verify: 'Verify your email',
  'reset-confirm': 'Choose a new password', 'verify-confirm': 'Confirm your email',
}

/** Sign in using Django cookies or complete an account email workflow. */
export default function AuthPage({ onSignIn }: { onSignIn: (account: Account) => void }) {
  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [link, setLink] = useState('')
  const [notice, setNotice] = useState('')
  const confirmation = mode.endsWith('-confirm')
  const mutation = useMutation({
    mutationFn: async () => {
      if (mode === 'login') {
        await api('/login/', { method: 'POST', body: { email, password } }, false)
        onSignIn(await api<Account>('/api/users/me/', {}, false))
      } else if (confirmation) {
        let parsed: URL
        try { parsed = new URL(link.trim()) } catch { throw new Error('Paste the full link from your email.') }
        const uid = parsed.searchParams.get('uid')
        const token = parsed.searchParams.get('token')
        if (!uid || !token) throw new Error('The link must include a user ID and verification token.')
        const reset = mode === 'reset-confirm'
        // Submit credentials only to our API even if the pasted link has another origin.
        const result = await api<{ detail: string }>(
          reset ? '/password-reset/confirm/' : '/api/users/email-verification/confirm/',
          { method: 'POST', body: { uid, token, ...(reset ? { new_password: password } : {}) } }, false,
        )
        setMode('login')
        setPassword('')
        setLink('')
        setNotice(result.detail)
      } else {
        const result = await api<{ detail: string }>(
          mode === 'reset' ? '/password-reset/' : '/api/users/email-verification/',
          { method: 'POST', body: { email } }, false,
        )
        setNotice(result.detail)
      }
    },
  })
  function changeMode(value: Mode) {
    setMode(value)
    setPassword('')
    setLink('')
    setNotice('')
    mutation.reset()
  }
  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }
  return <main className="auth-screen">
    <section className="auth-brand">
      <span className="brand-mark"><Shirt size={26} /></span>
      <div><h1>Rashid Jersey Store</h1><p>Manage your store from one workspace.</p></div>
    </section>
    <section className="auth-panel">
      <form className="auth-form" onSubmit={submit}>
        <h2>{titles[mode]}</h2>
        {mode === 'login' && <p>Use your verified administrator account.</p>}
        {notice && <div role="status" className="alert success">{notice}</div>}
        {mutation.error && <Alert error={mutation.error} />}
        {confirmation ? <label className="form-field">Link from your email
          <input required type="url" value={link} onChange={(event) => setLink(event.target.value)} />
        </label> : <label className="form-field">Email address
          <input required type="email" autoComplete="email" value={email}
            onChange={(event) => setEmail(event.target.value)} />
        </label>}
        {(mode === 'login' || mode === 'reset-confirm') && <label className="form-field">
          {mode === 'login' ? 'Password' : 'New password'}
          <input required type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            value={password} onChange={(event) => setPassword(event.target.value)} />
        </label>}
        <button className="button primary" type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? 'Please wait…' : mode === 'login' ? 'Sign in' : confirmation ? 'Confirm' : 'Send link'}
        </button>
        <div className="auth-links">
          {mode === 'login' ? <>
            <button type="button" className="text-button" onClick={() => changeMode('reset')}>Forgot password?</button>
            <button type="button" className="text-button" onClick={() => changeMode('verify')}>Verify email</button>
          </> : <>
            <button type="button" className="text-button" onClick={() => changeMode('login')}>Back to sign in</button>
            {!confirmation && <button type="button" className="text-button"
              onClick={() => changeMode(mode === 'reset' ? 'reset-confirm' : 'verify-confirm')}>I have a link</button>}
          </>}
        </div>
      </form>
    </section>
  </main>
}
