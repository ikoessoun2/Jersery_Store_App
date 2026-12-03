import { useState } from 'react'
import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { listPage } from '@/api/api'

/** Reset the cursor on a new search and retain the previous page while loading. */
export function useDirectory<T>(path: string, initialSearch = '') {
  const [page, setPage] = useState(1)
  const [input, setInput] = useState(initialSearch)
  const [search, setSearch] = useState(initialSearch)
  const [filters, setFilters] = useState<Record<string, string>>({})
  const query = useQuery({
    queryKey: ['directory', path, page, search, filters],
    queryFn: () => listPage<T>(path, page, search, 20, filters),
    placeholderData: keepPreviousData,
  })
  return {
    query, page, setPage, input, setInput, search, filters,
    onFilter: (key: string, value: string) => {
      setFilters((current) => ({ ...current, [key]: value }))
      setPage(1)
    },
    onSearch: (value: string) => {
      setSearch(value.trim())
      setPage(1)
    },
  }
}
