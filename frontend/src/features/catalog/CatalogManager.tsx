import { useState, type FormEvent } from 'react'
import { Link, useSearch } from '@tanstack/react-router'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Images, Pencil, Plus, Trash2 } from 'lucide-react'
import { api } from '@/api/api'
import type { CatalogRecord } from '@/api/types'
import { money, titleCase } from '@/app/format'
import DirectoryPanel from '@/components/DirectoryPanel'
import HelpTip from '@/components/HelpTip'
import RelatedPicker from '@/components/RelatedPicker'
import { Alert, Modal, PageHeading } from '@/components/Workspace'
import { resources, type CatalogField, type ResourceKey } from './resources'
import ProductPhotos from './ProductPhotos'

function CatalogInput({ field, value, name, change, optional }: {
  field: CatalogField; value: string; name?: string; change: (value: string) => void; optional: boolean
}) {
  const inputId = `catalog-field-${field.key}`
  return <div className="form-field">
    <div className="field-title">
      {field.relation ? <span>{field.label}</span> : <label htmlFor={inputId}>{field.label}</label>}
      {field.help && <HelpTip label={field.label}>{field.help}</HelpTip>}
    </div>
    {field.relation ? <RelatedPicker path={field.relation.path} label={field.label}
      placeholder={`Choose a ${field.relation.singular}`} value={value} initialName={name} onChange={change} />
      : field.type === 'textarea' ? <textarea id={inputId} value={value} rows={3} required={!optional}
        onChange={(event) => change(event.target.value)} />
        : <input id={inputId} value={value} required={!optional} type={field.type === 'price' ? 'number' : 'text'}
          step={field.type === 'price' ? '0.01' : undefined} onChange={(event) => change(event.target.value)} />}
  </div>
}

/** Translate named selections to the existing API write fields at submission. */
function CatalogEditor({ resource, record, close, saved }: {
  resource: ResourceKey; record?: CatalogRecord; close: () => void; saved: (message: string) => void
}) {
  const config = resources[resource]
  const fields: CatalogField[] = config.fields
  const [values, setValues] = useState(() =>
    Object.fromEntries(fields.map((field) => [field.key, String(record?.[field.key] ?? '')])),
  )
  const [validation, setValidation] = useState('')
  const mutation = useMutation({
    mutationFn: (body: Record<string, string | number>) =>
      api(`/api/${resource}/${record ? `${record.id}/` : ''}`, { method: record ? 'PATCH' : 'POST', body }),
    onSuccess: () => saved(`${titleCase(config.single)} ${record ? 'updated' : 'created'}.`),
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    const missing = fields.find((field) => field.relation && !values[field.key])
    if (missing?.relation) {
      setValidation(`Choose a ${missing.relation.singular} before saving.`)
      return
    }
    setValidation('')
    mutation.mutate(Object.fromEntries(fields.map((field) => [
      field.key, field.relation ? Number(values[field.key]) : values[field.key],
    ])))
  }
  return <Modal title={`${record ? 'Edit' : 'New'} ${config.single}`}
    description={!record ? config.empty : undefined}
    close={() => { if (!mutation.isPending) close() }}>
    <form className="dialog-body" onSubmit={submit}>
      {validation && <div className="alert error" role="alert">{validation}</div>}
      {mutation.error && <Alert error={mutation.error} />}
      {fields.map((field) => <CatalogInput key={field.key} field={field} value={values[field.key]}
        name={field.relation ? String(record?.[field.relation.name] ?? '') : undefined}
        optional={resource === 'categories' && field.key === 'description'}
        change={(value) => {
          setValidation('')
          setValues((previous) => ({ ...previous, [field.key]: value }))
        }} />)}
      <div className="dialog-actions">
        <button className="button secondary" type="button" onClick={close} disabled={mutation.isPending}>Cancel</button>
        <button className="button primary" type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? 'Saving…' : 'Save'}
        </button>
      </div>
    </form>
  </Modal>
}

function CatalogDelete({ resource, record, close, removed }: {
  resource: ResourceKey; record: CatalogRecord; close: () => void; removed: () => void
}) {
  const mutation = useMutation({
    mutationFn: () => api(`/api/${resource}/${record.id}/`, { method: 'DELETE' }),
    onSuccess: removed,
  })
  return <Modal title={`Delete ${resources[resource].single}?`}
    description={`${record.name ?? record.sku} will be removed from the catalog.`}
    close={() => { if (!mutation.isPending) close() }}>
    <div className="dialog-body">
      {mutation.error && <Alert error={mutation.error} />}
      <div className="dialog-actions">
        <button type="button" className="button secondary" onClick={close} disabled={mutation.isPending}>Cancel</button>
        <button type="button" className="button destructive" disabled={mutation.isPending}
          onClick={() => mutation.mutate()}>{mutation.isPending ? 'Deleting…' : 'Delete'}</button>
      </div>
    </div>
  </Modal>
}

/** Present named catalog relationships and the relevant management actions. */
export default function CatalogManager() {
  const client = useQueryClient()
  const { collection: resource = 'categories' } = useSearch({ from: '/_main/catalog' })
  const [editor, setEditor] = useState<{ record?: CatalogRecord } | null>(null)
  const [deletion, setDeletion] = useState<CatalogRecord | null>(null)
  const [gallery, setGallery] = useState<CatalogRecord | null>(null)
  const [notice, setNotice] = useState('')
  const config = resources[resource]
  const fields: CatalogField[] = config.fields
  function invalidate(message: string) {
    setEditor(null)
    setDeletion(null)
    setNotice(message)
    void client.invalidateQueries({ queryKey: ['directory'] })
    void client.invalidateQueries({ queryKey: ['catalog-lookup'] })
    void client.invalidateQueries({ queryKey: ['dashboard'] })
  }
  return <>
    <PageHeading title="Catalog" description="Organize products, sizes, and the versions you sell."
      action={<button className="button primary" onClick={() => setEditor({})}>
        <Plus size={17} />New {config.single}
      </button>} />
    <nav className="tabs" aria-label="Catalog collections">
      {(Object.keys(resources) as ResourceKey[]).map((key) => <Link key={key} to="/catalog"
        search={{ collection: key }} className={key === resource ? 'selected' : ''}
        onClick={() => { setNotice(''); setEditor(null); setDeletion(null) }}>{resources[key].label}</Link>)}
    </nav>
    {notice && <div className="alert success" role="status">{notice}</div>}
    <DirectoryPanel<CatalogRecord> key={resource} path={`/api/${resource}/`}
      filters={fields.flatMap((field) => field.relation ? [{
        key: field.key, label: `Filter by ${field.relation.singular}`,
        relation: field.relation.path, placeholder: `All ${field.relation.plural}`,
      }] : [])}
      title={config.label} searchLabel={`Search ${config.label.toLowerCase()}…`}
      emptyHint={config.empty} emptyAction={<button className="button primary" onClick={() => setEditor({})}>
        <Plus size={16} /> Add ${config.single}
      </button>}
      headings={[...fields.map((field) => field.label), 'Actions']} rowKey={(row) => row.id}
      renderRow={(row) => <>
        {fields.map((field, index) => <td key={field.key} className={index === 0 ? 'table-primary' : ''}>
          {field.relation ? row[field.relation.name] ?? '—'
            : field.type === 'price' && row.price ? money(row.price) : row[field.key] ?? '—'}
        </td>)}
        <td><div className="row-actions">
          {resource === 'products' && <button type="button" className="icon-button"
            aria-label={`Photos for ${row.name}`} onClick={() => setGallery(row)}><Images size={16} /></button>}
          <button type="button" className="icon-button" aria-label={`Edit ${row.name ?? row.sku}`}
            onClick={() => setEditor({ record: row })}><Pencil size={16} /></button>
          <button type="button" className="icon-button danger-text" aria-label={`Delete ${row.name ?? row.sku}`}
            onClick={() => setDeletion(row)}><Trash2 size={16} /></button>
        </div></td>
      </>} />
    {editor && <CatalogEditor resource={resource} record={editor.record} close={() => setEditor(null)} saved={invalidate} />}
    {deletion && <CatalogDelete resource={resource} record={deletion} close={() => setDeletion(null)}
      removed={() => invalidate(`${titleCase(config.single)} deleted.`)} />}
    {gallery && <ProductPhotos product={gallery} close={() => setGallery(null)} />}
  </>
}
