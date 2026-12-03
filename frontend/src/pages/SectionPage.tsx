import { notFound, useParams } from '@tanstack/react-router'
import AccountsPage from '@/features/accounts/AccountsPage'
import { MessagesPage, NotificationsPage } from '@/features/communication/CommunicationPages'
import InventoryPage from './InventoryPage'
import { OrdersPage, PaymentsPage, ReceiptsPage } from './OperationsPage'

const pages = {
  accounts: AccountsPage, inventory: InventoryPage, orders: OrdersPage,
  payments: PaymentsPage, receipts: ReceiptsPage,
  messages: MessagesPage, notifications: NotificationsPage,
}

/** Resolve known workspace sections and direct unknown URLs to the 404 page. */
export default function SectionPage() {
  const { section } = useParams({ from: '/_main/$section' })
  if (!Object.hasOwn(pages, section)) throw notFound()
  const Page = pages[section as keyof typeof pages]
  return <Page />
}
