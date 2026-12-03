import { Link } from '@tanstack/react-router'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Bell } from 'lucide-react'
import { useEffect } from 'react'
import { api } from '@/api/api'
import { communicationKey, communicationPath } from './paths'

/** Maintain one subscription for the signed-in workspace and reload persisted data after gaps. */
export function CommunicationBell() {
  const queries = useQueryClient()
  const unread = useQuery({
    queryKey: [...communicationKey, 'unread'],
    queryFn: () => api<{ count: number }>(communicationPath + 'notifications/unread/'),
    refetchInterval: 30_000,
  })

  useEffect(() => {
    let stopped = false
    let socket: WebSocket | undefined
    let timer: ReturnType<typeof setTimeout> | undefined
    let delay = 1000
    const synchronize = () => void queries.invalidateQueries({ queryKey: communicationKey })
    const connect = () => {
      if (stopped) return
      const address = new URL('/ws/communication/', window.location.href)
      address.protocol = address.protocol === 'https:' ? 'wss:' : 'ws:'
      socket = new WebSocket(address)
      socket.onopen = () => { delay = 1000; synchronize() }
      socket.onmessage = (message) => {
        try {
          const event = JSON.parse(message.data)
          if (event.type === 'notifications.changed' || event.type === 'conversation.changed') synchronize()
        } catch {
          // Malformed frames cannot change the displayed data.
        }
      }
      socket.onclose = () => {
        if (stopped) return
        // An HTTP read can refresh an expired access cookie before reconnecting.
        synchronize()
        timer = setTimeout(connect, delay)
        delay = Math.min(delay * 2, 30_000)
      }
    }
    connect()
    return () => {
      stopped = true
      clearTimeout(timer)
      socket?.close()
    }
  }, [queries])

  const count = unread.data?.count ?? 0
  return <Link className="icon-button communication-bell" to="/$section" params={{ section: 'notifications' }}
    aria-label={count ? `Notifications, ${count} unread` : 'Notifications'}>
    <Bell size={18} aria-hidden="true" />
    {count > 0 && <span aria-hidden="true">{count > 99 ? '99+' : count}</span>}
  </Link>
}
