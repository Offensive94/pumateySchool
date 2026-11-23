/**
 * Badge component.
 */

import { HTMLAttributes } from 'react'
import { cn } from '@/utils'

interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'primary' | 'secondary' | 'success' | 'warning' | 'danger' | 'info'
  size?: 'sm' | 'md'
}

export const Badge = ({ className, variant = 'secondary', size = 'md', children, ...props }: BadgeProps) => {
  const variants = {
    primary: 'bg-primary-100 text-primary-800',
    secondary: 'bg-secondary-100 text-secondary-800',
    success: 'bg-green-100 text-green-800',
    warning: 'bg-yellow-100 text-yellow-800',
    danger: 'bg-red-100 text-red-800',
    info: 'bg-blue-100 text-blue-800',
  }

  const sizes = {
    sm: 'px-2 py-0.5 text-xs',
    md: 'px-2.5 py-0.5 text-sm',
  }

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full font-medium',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {children}
    </span>
  )
}

/**
 * Grade badge specifically for grades 1-5
 */
export const GradeBadge = ({ grade, size = 'md' }: { grade: number; size?: 'sm' | 'md' }) => {
  const colors: Record<number, string> = {
    5: 'success',
    4: 'info',
    3: 'warning',
    2: 'danger',
    1: 'danger',
  }

  const labels: Record<number, string> = {
    5: '5 (Отл.)',
    4: '4 (Хор.)',
    3: '3 (Удовл.)',
    2: '2 (Неуд.)',
    1: '1 (Неуд.)',
  }

  return (
    <Badge variant={colors[grade] || 'secondary'} size={size}>
      {labels[grade] || String(grade)}
    </Badge>
  )
}

/**
 * Status badge for various statuses
 */
export const StatusBadge = ({ status, type = 'homework' }: { status: string; type?: 'homework' | 'submission' | 'message' }) => {
  const config: Record<string, Record<string, { variant: BadgeProps['variant']; label: string }>> = {
    homework: {
      assigned: { variant: 'secondary', label: 'Назначено' },
      in_progress: { variant: 'info', label: 'В процессе' },
      submitted: { variant: 'success', label: 'Сдано' },
      graded: { variant: 'primary', label: 'Оценено' },
      overdue: { variant: 'danger', label: 'Просрочено' },
    },
    submission: {
      not_submitted: { variant: 'secondary', label: 'Не сдано' },
      submitted: { variant: 'info', label: 'Сдано' },
      graded: { variant: 'success', label: 'Оценено' },
      returned: { variant: 'warning', label: 'На доработку' },
    },
    message: {
      unread: { variant: 'primary', label: 'Непрочитано' },
      read: { variant: 'secondary', label: 'Прочитано' },
      archived: { variant: 'secondary', label: 'В архиве' },
    },
  }

  const cfg = config[type]?.[status] || { variant: 'secondary', label: status }
  return <Badge variant={cfg.variant}>{cfg.label}</Badge>
}