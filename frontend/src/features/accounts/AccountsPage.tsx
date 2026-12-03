import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Mail, Pencil, Plus } from 'lucide-react'
import { api } from '@/api/api'
import type { Account } from '@/api/types'
import DirectoryPanel from '@/components/DirectoryPanel'
import { Alert, Badge, Modal, PageHeading } from '@/components/Workspace'

type Collection = 'admin' | 'customer'

function AccountForm({ collection, account, close, saved }: {
  collection: Collection; account?: Account; close: () => void; saved: (message: string) => void
}) {
  const [form, setForm] = useState({
    email: account?.email ?? '', first_name: account?.first_name ?? '',
    last_name: account?.last_name ?? '', phone_number: account?.phone_number ?? '',
    is_active: account?.is_active ?? true, password: '',
  })
  const mutation = useMutation({
    mutationFn: () => {
      const { password, is_active, ...contact } = form
      return api<Account>(`/api/users/${collection}/${account ? `${account.id}/` : ''}`, {
        method: account ? 'PATCH' : 'POST',
        body: account ? { ...contact, is_active } : { ...contact, password },
      })
    },
    onSuccess: () => saved(account ? 'Account updated.' : 'Account created. Email verification is required before sign-in.'),
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate()
  }
  return <Modal title={`${account ? 'Edit' : 'New'} ${collection === 'admin' ? 'administrator' : 'customer'}`}
    close={() => { if (!mutation.isPending) close() }}>
    <form className="dialog-body" onSubmit={submit}>
      {mutation.error && <Alert error={mutation.error} />}
      <div className="form-grid">
        <label className="form-field">First name<input required value={form.first_name}
          onChange={(event) => setForm({ ...form, first_name: event.target.value })} /></label>
        <label className="form-field">Last name<input required value={form.last_name}
          onChange={(event) => setForm({ ...form, last_name: event.target.value })} /></label>
      </div>
      <label className="form-field">Email address<input required type="email" value={form.email}
        onChange={(event) => setForm({ ...form, email: event.target.value })} /></label>
      {account?.email_is_verified && form.email.trim() !== account.email &&
        <p className="field-help">Double-check that this person can access the new address.</p>}
      <label className="form-field">Phone number<input required type="tel" value={form.phone_number}
        placeholder="+233241234567" onChange={(event) => setForm({ ...form, phone_number: event.target.value })} /></label>
      {account ? <label className="check-field">
        <input type="checkbox" checked={form.is_active}
          onChange={(event) => setForm({ ...form, is_active: event.target.checked })} /> Account active
      </label> : <label className="form-field">Password<input required type="password" autoComplete="new-password"
        value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} /></label>}
      <div className="dialog-actions">
        <button className="button secondary" type="button" onClick={close} disabled={mutation.isPending}>Cancel</button>
        <button className="button primary" type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? 'Saving…' : 'Save'}
        </button>
      </div>
    </form>
  </Modal>
}

export default function AccountsPage() {
  const queryClient = useQueryClient()
  const [collection, setCollection] = useState<Collection>('customer')
  const [editor, setEditor] = useState<{ account?: Account } | null>(null)
  const [notice, setNotice] = useState('')
  const verification = useMutation({
    mutationFn: (email: string) => api('/api/users/email-verification/', { method: 'POST', body: { email } }, false),
    onSuccess: () => setNotice('Verification requested. The configured mail backend delivers the link.'),
  })
  const label = collection === 'admin' ? 'administrator' : 'customer'
  return <>
    <PageHeading title="Accounts" description="Manage customer access and administrator accounts."
      action={<button type="button" className="button primary" onClick={() => setEditor({})}>
        <Plus size={17} />New {label}
      </button>} />
    <div className="tabs" aria-label="Account collections">
      {(['customer', 'admin'] as const).map((item) => <button type="button" key={item}
        className={collection === item ? 'selected' : ''} aria-pressed={collection === item}
        onClick={() => { setCollection(item); setNotice(''); verification.reset() }}>
        {item === 'admin' ? 'Administrators' : 'Customers'}
      </button>)}
    </div>
    {verification.error && <Alert error={verification.error} />}
    {notice && <div className="alert success" role="status">{notice}</div>}
    <DirectoryPanel<Account> key={collection} path={`/api/users/${collection}/`}
      title={`${label} directory`} filters={[{ key: "is_active", label: "All access statuses", options: [["true", "Active"], ["false", "Inactive"]] }, { key: "email_is_verified", label: "All email statuses", options: [["true", "Verified"], ["false", "Unverified"]] }]} searchLabel="Search name, email, or phone…"
      headings={['Account', 'Phone', 'Access', 'Email', 'Actions']} rowKey={(row) => row.id}
      renderRow={(row) => <>
        <td><strong className="table-primary">{`${row.first_name} ${row.last_name}`.trim() || row.email}</strong>
          <span className="cell-secondary">{row.email}</span></td>
        <td>{row.phone_number || '—'}</td>
        <td><Badge value={row.is_active ? 'active' : 'inactive'} /></td>
        <td><Badge value={row.email_is_verified ? 'verified' : 'unverified'} /></td>
        <td><div className="row-actions">
          {row.is_active && !row.email_is_verified && <button type="button" className="icon-button"
            aria-label={`Send verification to ${row.email}`} disabled={verification.isPending}
            onClick={() => verification.mutate(row.email)}><Mail size={16} /></button>}
          <button type="button" className="icon-button" aria-label={`Edit ${row.email}`}
            onClick={() => setEditor({ account: row })}><Pencil size={16} /></button>
        </div></td>
      </>} />
    {editor && <AccountForm collection={collection} account={editor.account}
      close={() => setEditor(null)} saved={(message) => {
        setNotice(message)
        setEditor(null)
        void queryClient.invalidateQueries({ queryKey: ['directory'] })
        void queryClient.invalidateQueries({ queryKey: ['dashboard'] })
        void queryClient.invalidateQueries({ queryKey: ['session'] })
      }} />}
  </>
}
