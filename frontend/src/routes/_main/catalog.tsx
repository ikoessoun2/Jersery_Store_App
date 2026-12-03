import { createFileRoute } from '@tanstack/react-router'
import { catalogCollection, type ResourceKey } from '@/features/catalog/resources'
import CatalogPage from '@/pages/CatalogPage'

export const Route = createFileRoute('/_main/catalog')({
  validateSearch: (search): { collection?: ResourceKey } => ({
    collection: search.collection === undefined ? undefined : catalogCollection(search.collection),
  }),
  component: CatalogPage,
})
