import { createFileRoute } from '@tanstack/react-router'
import SectionPage from '@/pages/SectionPage'

export const Route = createFileRoute('/_main/$section')({
  component: SectionPage,
  validateSearch: (search: Record<string, unknown>): { thread?: string; sku?: string; kind?: 'support' | 'direct' } => ({
    thread: typeof search.thread === 'string' ? search.thread : undefined,
    sku: typeof search.sku === 'string' ? search.sku : undefined,
    kind: search.kind === 'support' || search.kind === 'direct' ? search.kind : undefined,
  }),
})
