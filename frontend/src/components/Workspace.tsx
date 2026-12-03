/** Shared presentation and request states for operator pages. */

import { Search, PackageOpen, X, ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useRef, type FormEvent, type ReactNode } from 'react'
import { titleCase } from '@/app/format'
import type { PageResult } from '@/api/api'

export function PageHeading({ title, description, action }: {
  title: string; description: string; action?: ReactNode
}) {
  return <div className="page-heading">
    <div><h1>{title}</h1><p>{description}</p></div>
    {action}
  </div>
}

export function Alert({ error }: { error: unknown }) {
  return <div className="alert error" role="alert">
    {error instanceof Error ? error.message : 'Something went wrong. Please try again.'}
  </div>
}

export function Loading() {
  return <div className="loading" role="status"><span className="spinner" /> Loading records…</div>
}

export function Empty({ title = 'No records found', description }: {
  title?: string; description?: string
}) {
  return <div className="empty">
    <div className="empty-icon"><PackageOpen size={22} /></div>
    <strong>{title}</strong>
    {description && <p>{description}</p>}
  </div>
}

export function Badge({ value }: { value: string }) {
  const tone = ['active', 'paid', 'approved', 'verified', 'in stock'].includes(value) ? 'positive'
    : ['low stock', 'pending', 'unverified'].includes(value) ? 'warning'
    : ['out of stock', 'declined', 'expired'].includes(value) ? 'danger' : 'neutral'
  return <span className={`badge ${tone}`}><span />{titleCase(value)}</span>
}

export function SearchBar({ value, onChange, onSearch, placeholder }: {
  value: string; onChange: (value: string) => void; onSearch: (value: string) => void
  placeholder: string
}) {
  function submit(event: FormEvent) {
    event.preventDefault()
    onSearch(value)
  }
  return <form className="search-form" onSubmit={submit}>
    <div className="search-input"><Search size={17} aria-hidden="true" />
      <input type="search" aria-label="Search records" placeholder={placeholder}
        value={value} onChange={(event) => onChange(event.target.value)} />
    </div>
    <button className="button secondary" type="submit">Search</button>
    {value && <button className="button quiet" type="button" onClick={() => {
      onChange('')
      onSearch('')
    }}>Clear</button>}
  </form>
}

export function PageControls<T>({ data, page, setPage, size = 20 }: {
  data: PageResult<T>; page: number; setPage: (page: number) => void; size?: number
}) {
  const start = data.count === 0 ? 0 : (page - 1) * size + 1
  const end = Math.min(page * size, data.count)
  return <div className="pagination">
    <span>{start}–{end} of {data.count} records</span>
    <div className="page-buttons">
      <button type="button" className="icon-button" aria-label="Previous page"
        disabled={!data.previous} onClick={() => setPage(page - 1)}><ChevronLeft size={17} /></button>
      <span aria-label={`Page ${page}`}>{page}</span>
      <button type="button" className="icon-button" aria-label="Next page"
        disabled={!data.next} onClick={() => setPage(page + 1)}><ChevronRight size={17} /></button>
    </div>
  </div>
}

export function Modal({ title, description, close, children }: {
  title: string; description?: string; close: () => void; children: ReactNode
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const element = dialog.current
    element?.showModal()
    return () => element?.close()
  }, [])
  return <dialog className="dialog" ref={dialog} aria-label={title} onCancel={(event) => {
    event.preventDefault()
    close()
  }}>
    <div className="dialog-heading">
      <div><h2>{title}</h2>{description && <p>{description}</p>}</div>
      <button type="button" className="icon-button" aria-label="Close dialog" onClick={close}><X size={19} /></button>
    </div>
    {children}
  </dialog>
}
