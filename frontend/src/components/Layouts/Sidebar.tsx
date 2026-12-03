import { Link } from '@tanstack/react-router'
import { Boxes, CreditCard, LayoutDashboard, MessageCircle, Package, Receipt, Shirt, ShoppingBag, Users, X } from 'lucide-react'

const sections = [
  { key: 'inventory', label: 'Inventory', icon: Boxes },
  { key: 'accounts', label: 'Accounts', icon: Users },
  { key: 'orders', label: 'Orders', icon: ShoppingBag },
  { key: 'payments', label: 'Payments', icon: CreditCard },
  { key: 'receipts', label: 'Receipts', icon: Receipt },
]

/** Use client-side links so the Django deployment needs only its existing root entry point. */
export default function Sidebar({ open, close }: { open: boolean; close: () => void }) {
  const linkProps = { className: 'nav-link', activeProps: { className: 'nav-active' }, onClick: close }
  return <aside className={`sidebar ${open ? 'sidebar-open' : ''}`}>
    <div className="sidebar-brand">
      <span className="brand-mark"><Shirt size={21} /></span>
      <div><strong>Rashid</strong><small>JERSEY STORE</small></div>
      <button className="icon-button mobile-control" type="button" aria-label="Close navigation" onClick={close}><X size={20} /></button>
    </div>
    <nav aria-label="Main navigation">
      <span className="nav-title">Workspace</span>
      <Link to="/" activeOptions={{ exact: true }} {...linkProps}><LayoutDashboard size={18} />Overview</Link>
      <Link to="/$section" params={{ section: 'messages' }} {...linkProps}><MessageCircle size={18} />Messages</Link>
      <span className="nav-title">Management</span>
      <Link to="/catalog" {...linkProps}><Package size={18} />Catalog</Link>
      {sections.map(({ key, label, icon: Icon }) => <Link key={key} to="/$section" params={{ section: key }} {...linkProps}>
        <Icon size={18} />{label}
      </Link>)}
    </nav>
    <div className="sidebar-help"><a href="/frontend-docs/">Workspace handbook</a><br />
      <a href="/official-docs/">Backend handbook</a></div>
  </aside>
}
