/**
 * Sidebar navigation component.
 */

import { NavLink, useLocation } from 'react-router-dom'
import { useAuthStore } from '@/store/auth'
import { cn } from '@/utils'
import { Avatar } from '@/components/ui/Avatar'
import { Dropdown, UserMenu } from '@/components/ui/Dropdown'
import { Button } from '@/components/ui/Button'
import { getRoleLabel } from '@/utils'
import {
  LayoutDashboard,
  BookOpen,
  Calendar,
  Users,
  Award,
  ClipboardList,
  Bell,
  Settings,
  LogOut,
  User,
  Menu,
  X,
  ChevronDown,
} from 'lucide-react'

interface NavItem {
  label: string
  href: string
  icon: React.ReactNode
  roles: string[]
}

const navItems: NavItem[] = [
  { label: 'Главная', href: '/dashboard', icon: <LayoutDashboard className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent', 'accountant'] },
  { label: 'Дневник', href: '/grades', icon: <BookOpen className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent'] },
  { label: 'Домашние задания', href: '/homework', icon: <ClipboardList className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent'] },
  { label: 'Расписание', href: '/schedule', icon: <Calendar className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent'] },
  { label: 'Санкции', href: '/sanctions', icon: <Award className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent'] },
  { label: 'Уведомления', href: '/notifications', icon: <Bell className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent', 'accountant'] },
  { label: 'Пользователи', href: '/users', icon: <Users className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher'] },
  { label: 'Настройки', href: '/settings', icon: <Settings className="h-5 w-5" />, roles: ['director', 'deputy_director', 'head_teacher', 'teacher', 'student', 'parent', 'accountant'] },
]

export const Sidebar = () => {
  const location = useLocation()
  const { user, isAdmin, isTeacher, isStudent, isParent } = useAuthStore()

  const filteredNavItems = navItems.filter((item) => {
    if (!user) return false
    return item.roles.includes(user.role)
  })

  return (
    <aside className="fixed inset-y-0 left-0 z-50 w-64 bg-white border-r border-secondary-200 transform transition-transform duration-300 ease-in-out lg:translate-x-0">
      <div className="flex h-full flex-col">
        {/* Header */}
        <div className="flex h-16 items-center justify-between px-4 border-b border-secondary-200">
          <div className="flex items-center gap-2">
            <div className="h-8 w-8 rounded-lg bg-primary-600 flex items-center justify-center">
              <BookOpen className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-bold text-secondary-900">Pumatey School</span>
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1" role="navigation" aria-label="Main navigation">
          {filteredNavItems.map((item) => (
            <NavLink
              key={item.href}
              to={item.href}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-secondary-600 hover:bg-secondary-50 hover:text-secondary-900'
                )
              }
            >
              <span className={cn('h-5 w-5 flex-shrink-0', isActive ? 'text-primary-600' : 'text-secondary-400')}>
                {item.icon}
              </span>
              {item.label}
            </NavLink>
          ))}
        </nav>

        {/* User section */}
        <div className="p-4 border-t border-secondary-200">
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
    </aside>
  )
}