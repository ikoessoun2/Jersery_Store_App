import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { useQuery } from '@tanstack/react-query'
import { ArrowUpRight, CirclePoundSterling, Package, ShoppingBag, Users, RefreshCw } from 'lucide-react'
import { api } from '@/api/api'
import type { Dashboard, Order } from '@/api/types'
import { dateTime, money, number, shortDate, shortId } from '@/app/format'
import { Alert, Badge, Empty, Loading } from '@/components/Workspace'
import StoreSetup from '@/components/StoreSetup'
import HelpTip from '@/components/HelpTip'
import { OrderDetails } from './OperationsPage'

/** Render real operational metrics and a seven-day UTC activity series. */
export default function HomePage() {
  const { data, error, isPending, isFetching, refetch } = useQuery({
    queryKey: ['dashboard'],
    queryFn: () => api<Dashboard>('/api/admin/dashboard/'),
  })
  const [selected, setSelected] = useState<Order | null>(null)
  const metrics = data && [
    { label: 'Simulated revenue', value: data.simulated_revenue.length
      ? data.simulated_revenue.map((item) => money(item.amount, item.currency)).join(' · ') : '£0.00',
      note: 'Approved mock payments', icon: CirclePoundSterling, tone: 'violet' },
    { label: 'Checkout orders', value: number(data.orders),
      note: `${number(data.paid_orders)} marked paid`, icon: ShoppingBag, tone: 'blue' },
    { label: 'Available units', value: number(data.available_units),
      note: `Across ${number(data.variants)} variants`, icon: Package, tone: 'green' },
    { label: 'Customers', value: number(data.customers),
      note: `${number(data.products)} active catalog products`, icon: Users, tone: 'amber' },
  ]
  const maximum = Math.max(1, ...(data?.order_activity.flatMap((day) => [day.orders, day.paid]) ?? []))
  const healthy = data ? Math.max(0, data.variants - data.low_stock_variants - data.out_of_stock_variants) : 0
  return <>
    <section className="matchday-hero" aria-labelledby="store-overview">
      <div className="matchday-copy">
        <h1 id="store-overview">Overview</h1>
        <p>Get your jerseys and boots match-ready. Check stock, see what’s selling, and keep orders moving.</p>
        <div className="matchday-actions">
          <Link className="button primary" to="/catalog">Manage kits <ArrowUpRight size={16} /></Link>
          <button className="button secondary" type="button" disabled={isFetching}
            onClick={() => void refetch()}><RefreshCw size={16} />Refresh</button>
        </div>
      </div>
    </section>
    {isPending && <Loading />}
    {error && <Alert error={error} />}
    {data && metrics && <>
      <StoreSetup data={data} />
      <div className="metric-grid">
        {metrics.map(({ label, value, note, icon: Icon, tone }) => <article className="panel metric" key={label}>
          <div className={`metric-icon ${tone}`}><Icon size={19} aria-hidden="true" /></div>
          <span>{label}</span><strong>{value}</strong><small>{note}</small>
        </article>)}
      </div>
      <div className="analytics-grid">
        <section className="panel activity">
          <div className="panel-heading"><div><h2>Order activity</h2><p>Last 7 days · UTC</p></div></div>
          <div className="chart-legend"><span><i />Orders opened</span><span><i />Mock approvals</span></div>
          <div className="chart" aria-label="Seven-day order activity">
            {data.order_activity.map((day) => <div className="chart-day" key={day.date}>
              <div className="chart-bars" aria-label={`${day.date}: ${day.orders} orders, ${day.paid} approvals`}
                title={`${day.date}: ${day.orders} orders, ${day.paid} approvals`}>
                <i style={{ height: `max(3px, ${day.orders / maximum * 100}%)` }} />
                <i style={{ height: `max(3px, ${day.paid / maximum * 100}%)` }} />
              </div><span>{shortDate(day.date)}</span>
            </div>)}
          </div>
        </section>
        <section className="panel stock-health">
          <div className="panel-heading"><div><div className="field-title"><h2>Stock health</h2><HelpTip label="stock health">Low stock means five or fewer units are available to sell. Units held for checkout are excluded.</HelpTip></div><p>Active variants by units available</p></div></div>
          {[['In stock', healthy, 'green'], ['Low stock', data.low_stock_variants, 'amber'],
            ['Out of stock', data.out_of_stock_variants, 'red']].map(([label, value, color]) =>
            <div className="stock-meter" key={label}>
              <div><span>{label}</span><strong>{number(Number(value))}</strong></div>
              <span className="meter-track"><i className={String(color)}
                style={{ width: `${Number(value) / Math.max(1, data.variants) * 100}%` }} /></span>
            </div>)}
          <Link className="button secondary" to="/$section" params={{ section: 'inventory' }}>View inventory</Link>
        </section>
      </div>
      <section className="panel recent">
        <div className="panel-heading"><div><h2>Recent checkout orders</h2><p>Latest orders across the store</p></div>
          <Link className="button secondary compact" to="/$section" params={{ section: 'orders' }}>View orders</Link></div>
        {data.recent_orders.length ? <div className="table-scroll"><table>
          <thead><tr>{['Order', 'Customer', 'Status', 'Total', 'Created'].map((label) => <th key={label}>{label}</th>)}</tr></thead>
          <tbody>{data.recent_orders.map((order) => <tr key={order.id}>
            <td><button type="button" className="text-button mono" onClick={() => setSelected(order)}>#{shortId(order.id)}</button></td>
            <td>{order.customer_email}</td><td><Badge value={order.state} /></td>
            <td>{money(order.total, order.currency)}</td><td>{dateTime(order.created_at)}</td>
          </tr>)}</tbody>
        </table></div> : <Empty title="No checkout orders yet" />}
      </section>
    </>}
    {selected && <OrderDetails order={selected} close={() => setSelected(null)} />}
  </>
}
