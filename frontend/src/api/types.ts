/** Shapes returned by the administrative routes. */

export type Account = {
  id: number
  first_name: string
  last_name: string
  email: string
  phone_number: string
  role: 'ADMINISTRATOR' | 'CUSTOMER'
  is_active: boolean
  email_is_verified: boolean
}

export type CatalogRecord = {
  id: number
  name?: string
  description?: string
  category?: number
  category_name?: string
  product?: number
  product_name?: string
  size?: number
  size_name?: string
  sku?: string
  price?: string
}

export type Stock = {
  variant_id: number
  sku: string
  product: string
  size: string
  quantity: number
  reserved: number
  available: number
}

export type Line = {
  sku: string
  product_name: string
  quantity: number
  unit_price: string
}

export type Order = {
  id: string
  customer_email: string
  state: string
  total: string
  currency: string
  expires_at: string | null
  created_at: string
  receipt_id: string | null
  lines: Line[]
}

export type Payment = {
  id: string
  order_reference: string
  outcome: string
  amount: string
  currency: string
  created_at: string
}

export type Receipt = {
  id: string
  order_id: string
  payment_reference: string
  customer_email: string
  total: string
  currency: string
  issued_at: string
  lines: Line[]
}

export type Dashboard = {
  categories: number
  sizes: number
  products: number
  variants: number
  customers: number
  orders: number
  paid_orders: number
  available_units: number
  low_stock_variants: number
  out_of_stock_variants: number
  simulated_revenue: { amount: string; currency: string }[]
  order_activity: { date: string; orders: number; paid: number }[]
  recent_orders: Order[]
}
