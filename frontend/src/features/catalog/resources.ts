/** Group the catalog actions by the names administrators use. */
import type { CatalogRecord } from '@/api/types'

export type CatalogField = {
  key: keyof CatalogRecord
  label: string
  type?: 'textarea' | 'price'
  help?: string
  relation?: { path: string; name: keyof CatalogRecord; singular: string; plural: string }
}

export const resources = {
  categories: { label: 'Categories', single: 'category', empty: 'Start with a collection such as Club jerseys.', fields: [
    { key: 'name', label: 'Name', help: 'Choose a group that shoppers will recognize.' },
    { key: 'description', label: 'Description', type: 'textarea' },
  ] },
  products: { label: 'Products', single: 'product', empty: 'Add a jersey you want to sell. You can add sizes and stock after saving it.', fields: [
    { key: 'name', label: 'Name' },
    { key: 'category', label: 'Category', help: 'Choose the collection shoppers will browse.',
      relation: { path: '/api/categories/', name: 'category_name', singular: 'category', plural: 'categories' } },
    { key: 'description', label: 'Description', type: 'textarea' },
  ] },
  sizes: { label: 'Sizes', single: 'size', empty: 'Add labels such as Small, Medium, or Large.', fields: [
    { key: 'name', label: 'Name', help: 'Use the size label printed on the jersey.' },
  ] },
  'product-variants': { label: 'Variants', single: 'variant', empty: 'Pair an existing product with a size, then give it a price and a stock code.', fields: [
    { key: 'product', label: 'Product', relation: { path: '/api/products/', name: 'product_name', singular: 'product', plural: 'products' } },
    { key: 'size', label: 'Size', relation: { path: '/api/sizes/', name: 'size_name', singular: 'size', plural: 'sizes' } },
    { key: 'sku', label: 'Stock code', help: 'Use a unique label for this product and size, for example HOME-M.' },
    { key: 'price', label: 'Price (GBP)', type: 'price' },
  ] },
} satisfies Record<string, { label: string; single: string; empty: string; fields: CatalogField[] }>

export type ResourceKey = keyof typeof resources

export function catalogCollection(value: unknown): ResourceKey {
  return typeof value === 'string' && Object.hasOwn(resources, value) ? value as ResourceKey : 'categories'
}
