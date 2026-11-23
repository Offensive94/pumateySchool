/**
 * Notifications page.
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { notificationsApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Avatar } from '@/components/ui/Avatar'
import { formatDate, formatRelativeTime, getNotificationTypeLabel, getPriorityColor } from '@/utils'
import { Bell, Mail, Check, CheckCircle, Trash2, Filter, Download } from 'lucide-react'
import { cn } from '@/utils'

export default function NotificationsPage() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()

  const [filter, setFilter] = useState<'all' | 'unread'>('all')
  const [notifications, setNotifications] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [hasMore, setHasMore] = useState(true)

  // Fetch notifications
  const fetchNotifications = async (pageNum = 1, append = false) => {
    setIsLoading(true)
    try {
      const data = await notificationsApi.list({
        page: pageNum,
        page_size: 20,
        unread_only: filter === 'unread',
      })
      if (append) {
        setNotifications(prev => [...prev, ...data])
      } else {
        setNotifications(data)
      }
      setHasMore(data.length === 20)
    } catch (error) {
      console.error('Failed to fetch notifications:', error)
    } finally {
      setIsLoading(false)
    }
  }

  // Load on mount and filter change
  const { data: unreadCount } = useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: () => notificationsApi.getUnreadCount(),
    refetchInterval: 30000,
  })

  // Mutations
  const markAsReadMutation = useMutation({
    mutationFn: (id: string) => notificationsApi.markAsRead(id),
    onSuccess: (_, id) => {
      setNotifications(prev => prev.map(n => n.id === id ? { ...n, is_read: true, read_at: new Date().toISOString() } : n))
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] })
    },
  })

  const markAllAsReadMutation = useMutation({
    mutationFn: () => notificationsApi.markAllAsRead(),
    onSuccess: () => {
      setNotifications(prev => prev.map(n => ({ ...n, is_read: true, read_at: new Date().toISOString() })))
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] })
    },
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => notificationsApi.delete(id),
    onSuccess: (_, id) => {
      setNotifications(prev => prev.filter(n => n.id !== id))
    },
  })

  // Load initial data
  useState(() => {
    fetchNotifications(1)
  })

  // Load more
  const loadMore = () => {
    if (!isLoading && hasMore) {
      fetchNotifications(page + 1, true)
      setPage(p => p + 1)
    }
  }

  const handleNotificationClick = (notification: any) => {
    if (!notification.is_read) {
      markAsReadMutation.mutate(notification.id)
    }
    if (notification.link) {
      window.location.href = notification.link
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Уведомления</h1>
          <p className="text-secondary-500">Все ваши уведомления в одном месте</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-sm text-secondary-500">
            Непрочитано: <span className="font-medium text-primary-600">{unreadCount?.count || 0}</span>
          </span>
          {(unreadCount?.count || 0) > 0 && (
            <Button variant="outline" size="sm" onClick={() => markAllAsReadMutation.mutate()}>
              <CheckCircle className="h-4 w-4 mr-2" /> Прочитать все
            </Button>
          )}
        </div>
      </div>

      {/* Filter tabs */}
      <div className="flex gap-2 mb-4">
        <Button
          variant={filter === 'all' ? 'primary' : 'outline'}
          size="sm"
          onClick={() => { setFilter('all'); setPage(1); fetchNotifications(1); }}
        >
          Все
        </Button>
        <Button
          variant={filter === 'unread' ? 'primary' : 'outline'}
          size="sm"
          onClick={() => { setFilter('unread'); setPage(1); fetchNotifications(1); }}
        >
          <Bell className="h-4 w-4 mr-2" /> Непрочитанные
        </Button>
      </div>

      {/* Notifications list */}
      <Card>
        <CardContent className="p-0">
          {isLoading && notifications.length === 0 ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : notifications.length === 0 ? (
            <div className="p-8 text-center">
              <Bell className="h-12 w-12 text-secondary-300 mx-auto mb-4" />
              <h3 className="text-lg font-medium text-secondary-900 mb-1">Уведомлений нет</h3>
              <p className="text-secondary-500">Здесь будут появляться новые уведомления</p>
            </div>
          ) : (
            <div className="divide-y divide-secondary-100">
              {notifications.map((notification: any) => (
                <NotificationItem
                  key={notification.id}
                  notification={notification}
                  onClick={() => handleNotificationClick(notification)}
                  onMarkRead={() => markAsReadMutation.mutate(notification.id)}
                  onDelete={() => deleteMutation.mutate(notification.id)}
                />
              ))}
              {hasMore && (
                <div className="p-4 text-center border-t border-secondary-100">
                  <Button variant="ghost" onClick={loadMore} disabled={isLoading}>
                    {isLoading ? (
                      <span className="flex items-center gap-2">
                        <span className="animate-spin rounded-full h-4 w-4 border-b-2 border-primary-600" />
                        Загрузка...
                      </span>
                    ) : (
                      'Загрузить ещё'
                    )}
                  </Button>
                </div>
              )}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

function NotificationItem({ notification, onClick, onMarkRead, onDelete }: any) {
  const isUnread = !notification.is_read

  return (
    <div
      className={cn(
        'p-4 hover:bg-secondary-50 transition-colors cursor-pointer',
        isUnread ? 'bg-blue-50/30' : ''
      )}
      onClick={onClick}
      onContextMenu={(e) => e.preventDefault()}
    >
      <div className="flex items-start gap-3">
        <div className={cn(
          'p-2 rounded-lg flex-shrink-0',
          getPriorityColor(notification.priority).replace('text-', 'bg-').replace('bg-', 'bg-').replace('text-', 'bg-') + '/20'
        )}>
          <Bell className={cn('h-5 w-5', getPriorityColor(notification.priority))} />
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h4 className={cn('font-medium text-secondary-900', isUnread ? 'font-semibold' : '')}>
                {notification.title}
              </h4>
              <div className="flex items-center gap-2 mt-1">
                <Badge variant="secondary" size="sm">
                  {getNotificationTypeLabel(notification.notification_type)}
                </Badge>
                <Badge variant="secondary" size="sm" className={getPriorityColor(notification.priority)}>
                  {notification.priority}
                </Badge>
              </div>
            </div>
            <div className="flex items-center gap-1 text-secondary-400">
              <span className="text-xs whitespace-nowrap">{formatRelativeTime(notification.created_at)}</span>
              {isUnread && (
                <button
                  onClick={(e) => { e.stopPropagation(); onMarkRead(); }}
                  className="p-1 hover:bg-secondary-200 rounded"
                  aria-label="Отметить как прочитанное"
                >
                  <Check className="h-4 w-4" />
                </button>
              )}
              <button
                onClick={(e) => { e.stopPropagation(); onDelete(); }}
                className="p-1 hover:bg-secondary-200 rounded text-secondary-400"
                aria-label="Удалить"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          </div>

          <p className="text-secondary-600 mt-1 line-clamp-2">{notification.message}</p>

          <div className="flex items-center gap-2 mt-2 text-xs text-secondary-400">
            {notification.sender && (
              <>
                <Avatar name={notification.sender.full_name} size="xs" />
                <span>{notification.sender.full_name}</span>
              </>
            )}
            <span>•</span>
            <span>{formatDate(notification.created_at, 'dd.MM.yyyy HH:mm')}</span>
          </div>
        </div>
      </div>
    </div>
  )
}