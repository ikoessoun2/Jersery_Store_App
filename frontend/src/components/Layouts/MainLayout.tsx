import { useEffect, useState } from 'react'
import { Outlet, useLocation } from '@tanstack/react-router'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { LogOut, Menu } from 'lucide-react'
import { api, ApiError, SESSION_EXPIRED } from '@/api/api'
import type { Account } from '@/api/types'
import { titleCase } from '@/app/format'
import AuthPage from '@/pages/AuthPage'
import { Alert, Loading } from '@/components/Workspace'
import Sidebar from './Sidebar'
import { CommunicationBell } from '@/features/communication/live'

/** Gate the entire operator workspace on the actual account returned by Django. */
export default function MainLayout() {
  const queries = useQueryClient()
  const pathname = useLocation({ select: (location) => location.pathname })
  const [open, setOpen] = useState(false)
  useEffect(() => {
    // A refresh rejection can arrive from any screen using the shared API client.
    const endSession = () => {
      if (!queries.getQueryData<Account | null>(['session'])) return
      queries.setQueryData(['session'], null)
      queries.removeQueries({ predicate: (query) => query.queryKey[0] !== 'session' })
      setOpen(false)
    }
    window.addEventListener(SESSION_EXPIRED, endSession)
    return () => window.removeEventListener(SESSION_EXPIRED, endSession)
  }, [queries])
  const session = useQuery({
    queryKey: ['session'],
    retry: false,
    queryFn: async () => {
      try {
        return await api<Account>('/api/users/me/')
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }
    },
  })
  const logout = useMutation({
    mutationFn: async () => {
      try { await api('/token/logout/', { method: 'POST' }, false) }
      catch (error) { if (!(error instanceof ApiError && error.status === 401)) throw error }
    },
    onSuccess: () => {
      queries.setQueryData(['session'], null)
      queries.removeQueries({ predicate: (query) => query.queryKey[0] !== 'session' })
      setOpen(false)
    },
  })
  if (session.isPending) return <main className="full-screen"><Loading /></main>
  if (session.error) return <main className="full-screen"><div className="panel panel-padding">
    <Alert error={session.error} /><button className="button primary" onClick={() => void session.refetch()}>Try again</button>
  </div></main>
  const account = session.data
  if (!account) return <AuthPage onSignIn={(user) => {
    logout.reset()
    queries.setQueryData(['session'], user)
  }} />
  const signOut = <button type="button" className="button secondary" disabled={logout.isPending}
    onClick={() => logout.mutate()}><LogOut size={16} />Sign out</button>
  if (account.role !== 'ADMINISTRATOR') return <main className="full-screen"><div className="panel panel-padding">
    <h1>Administrator access required</h1><p>Sign in with an administrator account to continue.</p>
    {logout.error && <Alert error={logout.error} />}{signOut}
  </div></main>

  return <div className="shell">
    <a href="#workspace-content" onClick={(event) => {
      event.preventDefault()
      document.getElementById('workspace-content')?.focus()
    }} className="skip-link">Skip to main content</a>
    {open && <button className="navigation-overlay mobile-control" aria-label="Close sidebar"
      type="button" onClick={() => setOpen(false)} />}
    <Sidebar open={open} close={() => setOpen(false)} />
    <div className="workspace">
      <header className="topbar">
        <div className="topbar-left">
          <button type="button" className="icon-button mobile-control" aria-label="Open navigation"
            aria-expanded={open} onClick={() => setOpen(true)}><Menu size={22} /></button>
          <span>Store admin</span><span className="topbar-separator">/</span>
          <strong>{pathname === '/' ? 'Overview' : titleCase(pathname.split('/')[1])}</strong>
        </div>
        <div className="topbar-user">
          <CommunicationBell />
          <span className="avatar" aria-hidden="true">{(account.first_name || account.email).slice(0, 1).toUpperCase()}</span>
          <div className="account-caption"><strong>{`${account.first_name} ${account.last_name}`.trim() || account.email}</strong>
            <small>Administrator</small></div>
          {signOut}
        </div>
      </header>
      <main className="workspace-content" id="workspace-content" tabIndex={-1}>
        {logout.error && <Alert error={logout.error} />}
        <Outlet />
      </main>
    </div>
  </div>
}
