import { useDeferredValue, useId, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Check, ChevronDown, Search } from 'lucide-react'
import { listPage } from '@/api/api'
import type { CatalogRecord } from '@/api/types'
import { Alert } from './Workspace'

/** Resolve a relationship by its visible name. IDs are only passed to the API. */
export default function RelatedPicker({
  path, label, placeholder, value, initialName, onChange, allowClear = false,
}: {
  path: string; label: string; placeholder: string; value: string; initialName?: string
  onChange: (value: string) => void; allowClear?: boolean
}) {
  const panel = useId()
  const [open, setOpen] = useState(false)
  const [name, setName] = useState(initialName)
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const deferred = useDeferredValue(search)
  const query = useQuery({
    queryKey: ['catalog-lookup', path, deferred, page],
    queryFn: () => listPage<CatalogRecord>(path, page, deferred, 12),
    enabled: open,
  })
  const caption = value ? name || 'Selected item' : placeholder

  function choose(id: string, selectedName?: string) {
    setName(selectedName)
    onChange(id)
    setOpen(false)
  }

  return <div className="related-picker" onKeyDown={(event) => {
    if (event.key === 'Escape' && open) { event.stopPropagation(); setOpen(false) }
  }}>
    <button className="picker-trigger" type="button" aria-label={`${label}: ${caption}`}
      aria-expanded={open} aria-controls={panel} onClick={() => {
        if (!open) { setSearch(''); setPage(1) }
        setOpen(!open)
      }}>{caption}<ChevronDown size={16} aria-hidden="true" /></button>
    {open && <div id={panel} className="picker-options">
      <div className="search-input"><Search size={15} aria-hidden="true" />
        <input autoFocus type="search" aria-label={`Find ${label.toLowerCase()}`} placeholder="Search by name…"
          value={search} onChange={(event) => { setSearch(event.target.value); setPage(1) }} /></div>
      {allowClear && <button className="picker-option" type="button" onClick={() => choose('')}>{placeholder}</button>}
      {query.isPending && <p role="status">Finding matches…</p>}
      {query.error && <Alert error={query.error} />}
      {query.data?.results.map((item) => <button className="picker-option" type="button" key={item.id}
        onClick={() => choose(String(item.id), item.name)}>
        <span>{item.name}{item.category_name && <small>{item.category_name}</small>}</span>
        {String(item.id) === value && <Check size={16} aria-hidden="true" />}
      </button>)}
      {query.data && !query.data.results.length && <p>No matching records. {search ? 'Try another name.' : 'Add a record in Catalog first.'}</p>}
      {(query.data?.previous || query.data?.next) && <div className="picker-pages">
        <button type="button" className="text-button" disabled={!query.data?.previous} onClick={() => setPage(page - 1)}>Previous</button>
        <button type="button" className="text-button" disabled={!query.data?.next} onClick={() => setPage(page + 1)}>More</button>
      </div>}
    </div>}
  </div>
}
