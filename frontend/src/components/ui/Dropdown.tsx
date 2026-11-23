/**
 * Dropdown menu component.
 */

import { Fragment, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { ChevronDown, Check } from 'lucide-react'
import { cn } from '@/utils'
import { Button } from './Button'

interface DropdownItem {
  label: string
  onClick: () => void
  icon?: React.ReactNode
  disabled?: boolean
  danger?: boolean
  shortcut?: string
}

interface DropdownProps {
  trigger: React.ReactNode
  items: DropdownItem[]
  align?: 'left' | 'right'
  className?: string
}

export const Dropdown = ({ trigger, items, align = 'right', className }: DropdownProps) => {
  const [isOpen, setIsOpen] = useState(false)
  const dropdownRef = useRef<HTMLDivElement>(null)
  const triggerRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        if (triggerRef.current && !triggerRef.current.contains(event.target as Node)) {
          setIsOpen(false)
        }
      }
    }

    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setIsOpen(false)
        triggerRef.current?.focus()
      }
    }

    if (isOpen) {
      document.addEventListener('keydown', handleKeyDown)
    }
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isOpen])

  const handleItemClick = (onClick: () => void) => {
    onClick()
    setIsOpen(false)
  }

  const dropdownContent = (
    <Fragment>
      <div
        ref={triggerRef}
        onClick={() => setIsOpen(!isOpen)}
      >
        {trigger}
      </div>

      {isOpen && createPortal(
        <div
          ref={dropdownRef}
          className={cn(
            'fixed z-50 mt-1.5 min-w-[160px] bg-white rounded-lg border border-secondary-200 shadow-lg',
            'py-1',
            align === 'right' ? 'right-0' : 'left-0',
            className
          )}
          role="menu"
          aria-orientation="vertical"
        >
          {items.map((item, index) => (
            <button
              key={index}
              onClick={() => handleItemClick(item.onClick)}
              disabled={item.disabled}
              className={cn(
                'flex w-full items-center gap-2 px-3 py-2 text-sm',
                'hover:bg-secondary-50 focus:outline-none focus:bg-secondary-50',
                item.disabled ? 'opacity-50 cursor-not-allowed' : '',
                item.danger ? 'text-red-600' : 'text-secondary-700'
              )}
              role="menuitem"
              tabIndex={-1}
            >
              {item.icon && <span className="h-4 w-4 flex-shrink-0">{item.icon}</span>}
              <span className="flex-1 text-left">{item.label}</span>
              {item.shortcut && (
                <span className="text-secondary-400 text-xs font-mono">{item.shortcut}</span>
              )}
            </button>
          ))}
        </div>,
        document.body
      )}
    </Fragment>
  )

  return dropdownContent
}

/**
 * User menu dropdown
 */
interface UserMenuProps {
  user: {
    name: string
    email: string
    avatar?: string
    role: string
  }
  onProfile: () => void
  onSettings: () => void
  onLogout: () => void
}

export const UserMenu = ({ user, onProfile, onSettings, onLogout }: UserMenuProps) => {
  return (
    <Dropdown
      trigger={
        <Button variant="ghost" className="gap-2">
          <span className="h-8 w-8 rounded-full bg-primary-100 flex items-center justify-center text-primary-700 font-medium">
            {user.name?.split(' ').map(n => n[0]).join('') || 'U'}
          </span>
          <span className="hidden sm:block text-left">
            <p className="text-sm font-medium text-secondary-900">{user.name}</p>
            <p className="text-xs text-secondary-500">{getRoleLabel(user.role)}</p>
          </span>
          <ChevronDown className="h-4 w-4 text-secondary-400" />
        </Button>
      }
      items={[
        { label: 'Профиль', onClick: onProfile, icon: <UserIcon className="h-4 w-4" /> },
        { label: 'Настройки', onClick: onSettings, icon: <SettingsIcon className="h-4 w-4" /> },
        { label: 'Выход', onClick: onLogout, icon: <LogOutIcon className="h-4 w-4" />, danger: true },
      ]}
      align="right"
    />
  )
}

// Icon components
const UserIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 6a3.75 3.75 0 11-7.5 0 3.75 3.75 0 017.5 0zM21 12a9 9 0 00-9-9H4.5a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 004.5 21h15a2.25 2.25 0 002.25-2.25V15a2.25 2.25 0 00-.458-1.293z" />
  </svg>
)

const SettingsIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
    <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
  </svg>
)

const LogOutIcon = () => (
  <svg fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
    <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6a2.25 2.25 0 00-2.25 2.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15M12 9l-3 3m0 0l3 3m-3-3h12.75" />
  </svg>
)

import { getRoleLabel } from '@/utils'