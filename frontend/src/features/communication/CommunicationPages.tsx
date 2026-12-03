import { useDeferredValue, useRef, useState, type FormEvent } from 'react'
import { useNavigate, useSearch } from '@tanstack/react-router'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api, listPage } from '@/api/api'
import { dateTime } from '@/app/format'
import HelpTip from '@/components/HelpTip'
import { Alert, Empty, Loading, Modal, PageControls, PageHeading } from '@/components/Workspace'
import { communicationKey, communicationPath } from './paths'

type ConversationKind = 'support' | 'direct'
type Conversation = { id: string; kind: ConversationKind; title: string; updated_at: string }
type Message = { id: string; mine: boolean; sender_name: string; body: string; created_at: string }
type Colleague = { id: number; name: string }
type Notice = {
  id: string; title: string; kind: string; read_at: string | null; created_at: string
  data: { conversation_id?: string; sku?: string; available?: number }
}

const refreshInterval = 30_000

/** Send from the open thread and keep the same key for a retry of the same draft. */
function Thread({ thread }: { thread: Conversation }) {
  const queries = useQueryClient()
  const [page, setPage] = useState(1)
  const [draft, setDraft] = useState('')
  const attempt = useRef<{ body: string; client_id: string } | null>(null)
  const path = `${communicationPath}conversations/${thread.id}/messages/`
  const history = useQuery({
    queryKey: [...communicationKey, 'messages', thread.id, page],
    queryFn: () => listPage<Message>(path, page),
    refetchInterval: refreshInterval,
  })
  const send = useMutation({
    mutationFn: (body: { body: string; client_id: string }) => api(path, { method: 'POST', body }),
    onSuccess: () => {
      setDraft('')
      attempt.current = null
      setPage(1)
      void queries.invalidateQueries({ queryKey: communicationKey })
    },
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    const body = draft.trim()
    if (!body || send.isPending) return
    if (attempt.current?.body !== body) attempt.current = { body, client_id: crypto.randomUUID() }
    send.mutate(attempt.current)
  }

  return <section className="panel panel-padding communication-thread" aria-label="Open conversation">
    <h2>{thread.title}</h2>
    {history.isPending && <Loading />}
    {history.error && <Alert error={history.error} />}
    {history.data && <>
      {history.data.count === 0 && <Empty title="No messages yet" description="Send a message to start the conversation." />}
      <ol className="message-history" aria-label="Message history">
        {history.data.results.toReversed().map((message) => <li key={message.id} className={message.mine ? 'own-message' : ''}>
          <div><strong>{message.mine ? 'You' : message.sender_name}</strong>
            <time dateTime={message.created_at}>{dateTime(message.created_at)}</time></div>
          <p>{message.body}</p>
        </li>)}
      </ol>
      {history.data.count > 20 && <PageControls data={history.data} page={page} setPage={setPage} />}
    </>}
    <form onSubmit={submit} className="communication-form">
      {send.error && <Alert error={send.error} />}
      <label className="form-field">Your message<textarea rows={3} required maxLength={4000}
        disabled={send.isPending} value={draft} onChange={(event) => setDraft(event.target.value)} /></label>
      <button className="button primary" type="submit" disabled={!draft.trim() || send.isPending}>
        {send.isPending ? 'Sending…' : 'Send message'}
      </button>
    </form>
  </section>
}

/** Find colleagues by name and open the selected private thread. */
function ColleaguePicker({ close, select }: { close: () => void; select: (thread: Conversation) => void }) {
  const [search, setSearch] = useState('')
  const deferred = useDeferredValue(search)
  const [page, setPage] = useState(1)
  const colleagues = useQuery({
    queryKey: [...communicationKey, 'colleagues', deferred, page],
    queryFn: () => listPage<Colleague>(communicationPath + 'colleagues/', page, deferred),
  })
  const start = useMutation({
    mutationFn: (recipient: number) => api<Conversation>(communicationPath + 'direct/', {
      method: 'POST', body: { recipient },
    }),
    onSuccess: select,
  })
  return <Modal title="New private chat" description="Choose a colleague to start a one-on-one conversation." close={close}>
    <div className="dialog-body communication-form">
      <label className="form-field">Find a colleague<input type="search" autoFocus value={search}
        onChange={(event) => { setSearch(event.target.value); setPage(1) }} /></label>
      {colleagues.isPending && <Loading />}
      {(colleagues.error || start.error) && <Alert error={colleagues.error || start.error} />}
      {colleagues.data && <>
        {colleagues.data.count === 0 && <Empty title="No matching colleagues" />}
        <ul className="communication-list">{colleagues.data.results.map((person) => <li key={person.id}>
          <button className="button secondary" type="button" disabled={start.isPending}
            onClick={() => start.mutate(person.id)}>{person.name}</button>
        </li>)}</ul>
        {colleagues.data.count > 20 && <PageControls data={colleagues.data} page={page} setPage={setPage} />}
      </>}
    </div>
  </Modal>
}

/** Browse the shared support inbox or private chats, including links from notifications. */
export function MessagesPage() {
  const navigate = useNavigate({ from: '/$section' })
  const search = useSearch({ from: '/_main/$section' })
  const [page, setPage] = useState(1)
  const [picker, setPicker] = useState(false)
  const queries = useQueryClient()
  const thread = useQuery({
    queryKey: [...communicationKey, 'thread', search.thread],
    queryFn: () => api<Conversation>(`${communicationPath}conversations/${search.thread}/`),
    enabled: Boolean(search.thread),
  })
  const kind = search.kind ?? thread.data?.kind ?? 'support'
  const list = useQuery({
    queryKey: [...communicationKey, 'threads', kind, page],
    queryFn: () => listPage<Conversation>(communicationPath + 'conversations/', page, '', 20, { kind }),
    refetchInterval: refreshInterval,
  })
  function open(selected: Conversation) {
    setPicker(false)
    void queries.invalidateQueries({ queryKey: communicationKey })
    void navigate({ search: { thread: selected.id, kind: selected.kind } })
  }

  return <>
    <PageHeading title="Messages" description="Reply to shoppers or chat privately with a colleague."
      action={<button className="button primary" type="button" onClick={() => setPicker(true)}>New private chat</button>} />
    <div className="communication-tabs" aria-label="Conversation type">
      {(['support', 'direct'] as const).map((value) => <button key={value} type="button" aria-pressed={kind === value}
        className={`button ${kind === value ? 'primary' : 'secondary'}`} onClick={() => {
          setPage(1)
          void navigate({ search: { kind: value } })
        }}>{value === 'support' ? 'Support inbox' : 'Private chats'}</button>)}
      <HelpTip label="the support inbox">All administrators can reply to shoppers here. Private chats are visible to the two participants.</HelpTip>
    </div>
    <div className="communication-layout">
      <section className="panel panel-padding" aria-label="Conversations">
        {list.isPending && <Loading />}
        {list.error && <Alert error={list.error} />}
        {list.data && <>
          {list.data.count === 0 && <Empty title={kind === 'support' ? 'No support messages' : 'No private chats'} />}
          <ul className="communication-list">{list.data.results.map((item) => <li key={item.id}>
            <button type="button" aria-pressed={search.thread === item.id} className="button secondary"
              onClick={() => open(item)}>{item.title}</button>
          </li>)}</ul>
          {list.data.count > 20 && <PageControls data={list.data} page={page} setPage={setPage} />}
        </>}
      </section>
      {thread.data ? <Thread key={thread.data.id} thread={thread.data} />
        : <section className="panel">{thread.error ? <Alert error={thread.error} />
          : search.thread ? <Loading /> : <Empty title="Select a conversation" description="Choose a name to read or reply." />}</section>}
    </div>
    {picker && <ColleaguePicker close={() => setPicker(false)} select={open} />}
  </>
}

/** Display per-recipient notifications and take the user directly to the relevant screen. */
export function NotificationsPage() {
  const [unread, setUnread] = useState(false)
  const [page, setPage] = useState(1)
  const queries = useQueryClient()
  const navigate = useNavigate()
  const notices = useQuery({
    queryKey: [...communicationKey, 'notices', unread, page],
    queryFn: () => listPage<Notice>(communicationPath + 'notifications/', page, '', 20, { unread: String(unread) }),
    refetchInterval: refreshInterval,
  })
  const mark = useMutation({
    mutationFn: (notice: Notice) => api(`${communicationPath}notifications/${notice.id}/read/`, { method: 'POST' }),
    onSuccess: () => {
      if (unread) setPage(1)
      void queries.invalidateQueries({ queryKey: communicationKey })
    },
  })
  function open(notice: Notice) {
    if (!notice.read_at) mark.mutate(notice)
    if (notice.data.conversation_id) {
      void navigate({ to: '/$section', params: { section: 'messages' }, search: { thread: notice.data.conversation_id } })
    } else if (notice.data.sku) {
      void navigate({ to: '/$section', params: { section: 'inventory' }, search: { sku: notice.data.sku } })
    }
  }
  return <>
    <PageHeading title="Notifications" description="See new conversations and stock that needs attention." />
    <section className="panel panel-padding">
      <label className="communication-tabs"><input type="checkbox" checked={unread} onChange={(event) => {
        setUnread(event.target.checked)
        setPage(1)
      }} />Unread only</label>
      {notices.isPending && <Loading />}
      {(notices.error || mark.error) && <Alert error={notices.error || mark.error} />}
      {notices.data && <>
        {notices.data.count === 0 && <Empty title={unread ? 'You’re all caught up' : 'No notifications yet'} />}
        <ul className="notice-list">{notices.data.results.map((notice) => <li key={notice.id}>
          <div><strong>{notice.title}</strong>{!notice.read_at && <small>Unread</small>}
            <p>{dateTime(notice.created_at)}{notice.data.available !== undefined && ` · ${notice.data.available} available`}</p></div>
          <div className="communication-tabs">
            {(notice.data.conversation_id || notice.data.sku) && <button className="button secondary compact" type="button"
              onClick={() => open(notice)}>{notice.data.conversation_id ? 'Open conversation' : 'View stock'}</button>}
            {!notice.read_at && <button className="button quiet compact" type="button"
              disabled={mark.isPending} onClick={() => mark.mutate(notice)}>Mark as read</button>}
          </div>
        </li>)}</ul>
        {notices.data.count > 20 && <PageControls data={notices.data} page={page} setPage={setPage} />}
      </>}
    </section>
  </>
}
