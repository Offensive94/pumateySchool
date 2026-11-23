/**
 * Top bar component with notifications and user menu.
 */

import { useAuthStore, useUIStore } from '@/store'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Avatar } from '@/components/ui/Avatar'
import { Dropdown, UserMenu } from '@/components/ui/Dropdown'
import { cn } from '@/utils'
import { Menu, Bell, Sun, Moon, ChevronDown } from 'lucide-react'

export const TopBar = () => {
  const { user, isAuthenticated } = useAuthStore()
  const { sidebarOpen, setSidebarOpen, theme, toggleTheme } = useUIStore()
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [unreadCount, setUnreadCount] = useState(0)

  // Fetch unread count on mount
  useEffect(() => {
    if (isAuthenticated) {
      fetchUnreadCount()
      const interval = setInterval(fetchUnreadCount, 30000)
      return () => clearInterval(interval)
    }
  }, [isAuthenticated])

  const fetchUnreadCount = async () => {
    try {
      const { notificationsApi } = await import('@/services/api')
      const { count } = await notificationsApi.getUnreadCount()
      setUnreadCount(count)
    } catch {
      // Ignore errors
    }
  }

  return (
    <header className="sticky top-0 z-40 bg-white border-b border-secondary-200">
      <div className="flex h-16 items-center justify-between px-4">
        {/* Left side */}
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="sm"
            className="lg:hidden"
            onClick={() => setSidebarOpen(!sidebarOpen)}
            aria-label={sidebarOpen ? 'Close sidebar' : 'Open sidebar'}
          >
            {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>

          <div className="hidden sm:block">
            <h1 className="text-xl font-bold text-secondary-900">Pumatey School</h1>
          </div>
        </div>

        {/* Right side */}
        <div className="flex items-center gap-2">
          {/* Theme toggle */}
          <Button
            variant="ghost"
            size="sm"
            onClick={toggleTheme}
            aria-label={theme === 'light' ? 'Switch to dark mode' : 'Switch to light mode'}
          >
            {theme === 'light' ? <Moon className="h-5 w-5" /> : <Sun className="h-5 w-5" />}
          </Button>

          {/* Notifications */}
          {isAuthenticated && (
            <Dropdown
              trigger={
                <Button variant="ghost" size="sm" className="relative">
                  <Bell className="h-5 w-5 text-secondary-600" />
                  {unreadCount > 0 && (
                    <span className="absolute -top-1 -right-1 h-5 w-5 rounded-full bg-red-500 text-white text-xs font-medium flex items-center justify-center">
                      {unreadCount > 9 ? '9+' : unreadCount}
                    </span>
                  )}
                </Button>
              }
              items={[
                { label: 'Просмотреть все', onClick: () => window.location.href = '/notifications', icon: <Bell className="h-4 w-4" /> },
                { label: 'Отметить все как прочитанные', onClick: () => {}, icon: <Check className="h-4 w-4" /> },
              ]}
              align="right"
            />
          )}

          {/* User menu */}
          {user && (
            <UserMenu
              user={{
                name: user.full_name,
                email: user.email,
                role: user.role,
              }}
              onProfile={() => window.location.href = '/profile'}
              onSettings={() => window.location.href = '/settings'}
              onLogout={() => useAuthStore.getState().clearAuth()}
            />
          )}
        </div>
      </div>
    </header>
  )
}

import { useState, useEffect } from 'react'
import { Check, X } from 'lucide-react'