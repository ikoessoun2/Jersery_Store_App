import { useRef, useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useSearch } from '@tanstack/react-router'
import { SlidersHorizontal } from 'lucide-react'
import { api } from '@/api/api'
import type { Stock } from '@/api/types'
import { number } from '@/app/format'
import HelpTip from '@/components/HelpTip'
import DirectoryPanel from '@/components/DirectoryPanel'
import { Alert, Badge, Modal, PageHeading } from '@/components/Workspace'

/** Retain the retry key for the same movement when the result is uncertain. */
function AdjustmentForm({ stock, close, saved }: {
  stock: Stock; close: () => void; saved: (quantity: number) => void
}) {
  const [delta, setDelta] = useState('')
  const [reason, setReason] = useState('')
  const [invalid, setInvalid] = useState('')
  const attempt = useRef<{ fingerprint: string; key: string } | null>(null)
  const mutation = useMutation({
    mutationFn: (body: { delta: number; reason: string; idempotency_key: string }) =>
      api<{ quantity: number }>(`/api/inventory/${stock.variant_id}/adjustments/`, { method: 'POST', body }),
    onSuccess: (record) => saved(record.quantity),
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    const change = Number(delta)
    if (!Number.isInteger(change) || change === 0 || !reason.trim()) {
      setInvalid('Enter a nonzero whole number and a reason.')
      return
    }
    setInvalid('')
    const input = { delta: change, reason: reason.trim() }
    const fingerprint = JSON.stringify(input)
    if (attempt.current?.fingerprint !== fingerprint) {
      attempt.current = { fingerprint, key: crypto.randomUUID() }
    }
    mutation.mutate({ ...input, idempotency_key: attempt.current.key })
  }

  return <Modal title={`Adjust stock for ${stock.sku}`}
    description={`${number(stock.quantity)} on hand · ${number(stock.reserved)} reserved`}
    close={() => { if (!mutation.isPending) close() }}>
    <form className="dialog-body" onSubmit={submit}>
      {invalid && <div className="alert error" role="alert">{invalid}</div>}
      {mutation.error && <Alert error={mutation.error} />}
      <div className="form-field"><span className="field-title"><label htmlFor="stock-delta">Quantity change</label><HelpTip label="quantity change">Enter a positive number to add stock, or a negative number to record missing or damaged stock.</HelpTip></span><input id="stock-delta" autoFocus type="number" step="1" required
        placeholder="For example 5 or -2" value={delta} onChange={(event) => setDelta(event.target.value)} /></div>
      <label className="form-field">Reason<textarea rows={3} required maxLength={255} value={reason}
        onChange={(event) => setReason(event.target.value)} /></label>
      <div className="dialog-actions">
        <button type="button" className="button secondary" disabled={mutation.isPending} onClick={close}>Cancel</button>
        <button type="submit" className="button primary" disabled={mutation.isPending}>
          {mutation.isPending ? 'Saving…' : 'Save adjustment'}
        </button>
      </div>
    </form>
  </Modal>
}

export default function InventoryPage() {
  const client = useQueryClient()
  const { sku } = useSearch({ from: '/_main/$section' })
  const [selected, setSelected] = useState<Stock | null>(null)
  const [notice, setNotice] = useState('')
  return <>
    <PageHeading title="Inventory" description="Review available stock and record stock movements by variant." />
    {notice && <div className="alert success" role="status">{notice}</div>}
    <DirectoryPanel<Stock> key={sku ?? ''} initialSearch={sku} path="/api/admin/inventory/" title="Stock positions"
      filters={[{ key: "stock_status", label: "All stock statuses", options: [["in", "In stock"], ["low", "Low stock"], ["out", "Out of stock"]] }]} searchLabel="Search product, size, or stock code…" emptyHint="Add a product variant in Catalog before recording stock." rowKey={(row) => row.variant_id}
      headings={['Variant', 'On hand', 'Reserved', 'Available', 'Status', 'Actions']}
      renderRow={(row) => <>
        <td><strong className="table-primary">{row.sku}</strong>
          <span className="cell-secondary">{row.product} · {row.size}</span></td>
        <td>{number(row.quantity)}</td><td>{number(row.reserved)}</td>
        <td className="table-primary">{number(row.available)}</td>
        <td><Badge value={row.available <= 0 ? 'out of stock' : row.available <= 5 ? 'low stock' : 'in stock'} /></td>
        <td><button type="button" className="button secondary compact" aria-label={`Adjust ${row.sku}`}
          onClick={() => setSelected(row)}><SlidersHorizontal size={15} />Adjust</button></td>
      </>} />
    {selected && <AdjustmentForm stock={selected} close={() => setSelected(null)} saved={(quantity) => {
      setNotice(`Stock adjusted. ${selected.sku} has ${number(quantity)} units on hand.`)
      setSelected(null)
      void client.invalidateQueries({ queryKey: ['directory'] })
      void client.invalidateQueries({ queryKey: ['dashboard'] })
    }} />}
  </>
}
