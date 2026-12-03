import { Link } from '@tanstack/react-router'
import { Check, CircleDot } from 'lucide-react'
import type { Dashboard } from '@/api/types'

const steps = [
  { key: 'categories', collection: 'categories', title: 'Add a category', hint: 'Group jerseys into collections shoppers can browse.' },
  { key: 'sizes', collection: 'sizes', title: 'Add a size', hint: 'Start with the size labels shown on your jerseys.' },
  { key: 'products', collection: 'products', title: 'Add a product', hint: 'Name the jersey and choose a collection.' },
  { key: 'variants', collection: 'product-variants', title: 'Add a variant', hint: 'Choose a jersey and size, then set its price.' },
] as const

/** Guide a new store from its first collection through stock readiness. */
export default function StoreSetup({ data }: { data: Dashboard }) {
  if (steps.every((step) => data[step.key] > 0) && (data.available_units > 0 || data.orders > 0)) return null
  return <section className="panel setup-panel" aria-labelledby="setup-title">
    <div className="panel-heading">
      <div><h2 id="setup-title">Set up your store</h2><p>Start with your catalog, then put your first jersey in stock.</p></div>
    </div>
    <ol className="setup-steps">
      {steps.map((step) => <li key={step.key}>
        <span className={`setup-icon ${data[step.key] > 0 ? 'complete' : ''}`}>
          {data[step.key] > 0 ? <Check size={16} aria-label="Done" /> : <CircleDot size={16} aria-hidden="true" />}
        </span>
        <div><Link className="text-button" to="/catalog" search={{ collection: step.collection }}>{step.title}</Link>
          <p>{step.hint}</p></div>
      </li>)}
      <li>
        <span className={`setup-icon ${data.available_units > 0 ? 'complete' : ''}`}>
          {data.available_units > 0 ? <Check size={16} aria-label="Done" /> : <CircleDot size={16} aria-hidden="true" />}
        </span>
        <div><Link className="text-button" to="/$section" params={{ section: 'inventory' }}>Add stock</Link>
          <p>Find a variant, choose Adjust, and enter the units you received.</p></div>
      </li>
    </ol>
  </section>
}
