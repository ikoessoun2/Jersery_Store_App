import { useState } from 'react'
import { Eye } from 'lucide-react'
import type { Line, Order, Payment, Receipt } from '@/api/types'
import { dateTime, money, number, shortId } from '@/app/format'
import DirectoryPanel from '@/components/DirectoryPanel'
import { Badge, Modal, PageHeading } from '@/components/Workspace'

function Lines({ lines, currency }: { lines: Line[]; currency: string }) {
  if (!lines.length) return null
  return <div className="detail-lines">
    {lines.map((line, index) => <div className="detail-line" key={`${line.sku}-${index}`}>
      <div><strong>{line.product_name}</strong><span className="cell-secondary">{line.sku}</span></div>
      <span>{number(line.quantity)} × {money(line.unit_price, currency)}</span>
    </div>)}
  </div>
}

export function OrderDetails({ order, close }: { order: Order; close: () => void }) {
  return <Modal title={`Order #${shortId(order.id)}`} close={close}>
    <div className="dialog-body">
      <dl className="detail-grid">
        <div><dt>Status</dt><dd><Badge value={order.state} /></dd></div>
        <div><dt>Total</dt><dd>{money(order.total, order.currency)}</dd></div>
        <div><dt>Customer</dt><dd>{order.customer_email}</dd></div>
        <div><dt>Created</dt><dd>{dateTime(order.created_at)}</dd></div>
        <div><dt>Order reference</dt><dd className="wrap">{order.id}</dd></div>
        <div><dt>Receipt</dt><dd className="wrap">{order.receipt_id ?? 'Not issued'}</dd></div>
      </dl>
      <Lines lines={order.lines ?? []} currency={order.currency} />
    </div>
  </Modal>
}

export function OrdersPage() {
  const [selected, setSelected] = useState<Order | null>(null)
  return <>
    <PageHeading title="Orders" description="Inspect checkout history, order status, and frozen line items." />
    <DirectoryPanel<Order> path="/api/admin/orders/" title="Checkout orders"
      filters={[{ key: "state", label: "All order statuses", options: [["pending", "Pending"], ["paid", "Paid"], ["declined", "Declined"], ["cancelled", "Cancelled"], ["expired", "Expired"]] }]} searchLabel="Search order reference, customer, or stock code…" rowKey={(row) => row.id}
      headings={['Order', 'Customer', 'Status', 'Total', 'Created', 'Actions']}
      renderRow={(row) => <>
        <td className="table-primary mono">#{shortId(row.id)}</td><td>{row.customer_email}</td>
        <td><Badge value={row.state} /></td><td className="table-primary">{money(row.total, row.currency)}</td>
        <td>{dateTime(row.created_at)}</td>
        <td><button className="icon-button" aria-label="View order" onClick={() => setSelected(row)}><Eye size={17} /></button></td>
      </>} />
    {selected && <OrderDetails order={selected} close={() => setSelected(null)} />}
  </>
}

export function PaymentsPage() {
  return <>
    <PageHeading title="Payments" description="Review simulated payment results and match them to checkout orders." />
    <div className="alert info">These records come from the local payment simulator. No money was collected.</div>
    <DirectoryPanel<Payment> path="/api/admin/payments/" title="Simulated payments"
      filters={[{ key: "outcome", label: "All outcomes", options: [["approved", "Approved"], ["declined", "Declined"]] }]} searchLabel="Search payment, order, outcome, or currency…" rowKey={(row) => row.id}
      headings={['Payment reference', 'Order reference', 'Outcome', 'Amount', 'Recorded']}
      renderRow={(row) => <>
        <td className="mono table-primary wrap">{row.id}</td><td className="mono wrap">{row.order_reference}</td>
        <td><Badge value={row.outcome} /></td><td className="table-primary">{money(row.amount, row.currency)}</td>
        <td>{dateTime(row.created_at)}</td>
      </>} />
  </>
}

export function ReceiptsPage() {
  const [selected, setSelected] = useState<Receipt | null>(null)
  return <>
    <PageHeading title="Receipts" description="Find issued receipts and review the order and payment references." />
    <DirectoryPanel<Receipt> path="/api/admin/receipts/" title="Issued receipts"
      searchLabel="Search receipt, order, payment, or email…" rowKey={(row) => row.id}
      headings={['Receipt', 'Customer', 'Order', 'Total', 'Issued', 'Actions']}
      renderRow={(row) => <>
        <td className="mono table-primary">#{shortId(row.id)}</td><td>{row.customer_email}</td>
        <td className="mono">#{shortId(row.order_id)}</td><td>{money(row.total, row.currency)}</td>
        <td>{dateTime(row.issued_at)}</td>
        <td><button className="icon-button" aria-label="View receipt" onClick={() => setSelected(row)}><Eye size={17} /></button></td>
      </>} />
    {selected && <Modal title={`Receipt #${shortId(selected.id)}`} close={() => setSelected(null)}>
      <div className="dialog-body">
        <dl className="detail-grid">
          <div><dt>Total</dt><dd>{money(selected.total, selected.currency)}</dd></div>
          <div><dt>Issued</dt><dd>{dateTime(selected.issued_at)}</dd></div>
          <div><dt>Order reference</dt><dd className="wrap">{selected.order_id}</dd></div>
          <div><dt>Payment reference</dt><dd className="wrap">{selected.payment_reference}</dd></div>
        </dl>
        <Lines lines={selected.lines} currency={selected.currency} />
      </div>
    </Modal>}
  </>
}
