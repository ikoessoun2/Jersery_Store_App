import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createHashHistory, createRouter, RouterProvider } from '@tanstack/react-router'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import '@fontsource-variable/inter'
import './index.css'
import { routeTree } from '../routeTree.gen'

const client = new QueryClient({
  defaultOptions: { queries: { staleTime: 15_000, retry: false } },
})
// Hash URLs support direct refresh on Django's existing root entry.
const router = createRouter({ routeTree, history: createHashHistory() })

declare module '@tanstack/react-router' {
  interface Register { router: typeof router }
}

createRoot(document.getElementById('root')!).render(
  <StrictMode><QueryClientProvider client={client}><RouterProvider router={router} /></QueryClientProvider></StrictMode>,
)
