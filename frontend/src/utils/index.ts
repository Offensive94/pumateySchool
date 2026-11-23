/**
 * Utility functions.
 */

import { clsx, type ClassValue } from 'clsx'
import { twMerge } from 'tailwind-merge'
import { format, formatDistanceToNow, parseISO, isToday, isTomorrow, isYesterday } from 'date-fns'
import { ru } from 'date-fns/locale'

/**
 * Merge class names with tailwind-merge
 */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Format date for display
 */
export function formatDate(dateString: string, pattern = 'dd.MM.yyyy'): string {
  try {
    return format(parseISO(dateString), pattern, { locale: ru })
  } catch {
    return dateString
  }
}

/**
 * Format date and time
 */
export function formatDateTime(dateString: string): string {
  return formatDate(dateString, 'dd.MM.yyyy HH:mm')
}

/**
 * Format time only
 */
export function formatTime(dateString: string): string {
  return formatDate(dateString, 'HH:mm')
}

/**
 * Format relative time (e.g., "2 hours ago")
 */
export function formatRelativeTime(dateString: string): string {
  try {
    return formatDistanceToNow(parseISO(dateString), { addSuffix: true, locale: ru })
  } catch {
    return dateString
  }
}

/**
 * Get day name in Russian
 */
export function getDayName(day: number): string {
  const days = [
    'Воскресенье',
    'Понедельник',
    'Вторник',
    'Среда',
    'Четверг',
    'Пятница',
    'Суббота',
  ]
  return days[day] || ''
}

/**
 * Get short day name
 */
export function getShortDayName(day: number): string {
  const days = ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб']
  return days[day] || ''
}

/**
 * Check if date is today
 */
export function isDateToday(dateString: string): boolean {
  try {
    return isToday(parseISO(dateString))
  } catch {
    return false
  }
}

/**
 * Check if date is tomorrow
 */
export function isDateTomorrow(dateString: string): boolean {
  try {
    return isTomorrow(parseISO(dateString))
  } catch {
    return false
  }
}

/**
 * Check if date is yesterday
 */
export function isDateYesterday(dateString: string): boolean {
  try {
    return isYesterday(parseISO(dateString))
  } catch {
    return false
  }
}

/**
 * Get grade color class
 */
export function getGradeColor(grade: number): string {
  switch (grade) {
    case 5:
      return 'text-green-600 bg-green-100'
    case 4:
      return 'text-blue-600 bg-blue-100'
    case 3:
      return 'text-yellow-600 bg-yellow-100'
    case 2:
      return 'text-orange-600 bg-orange-100'
    case 1:
      return 'text-red-600 bg-red-100'
    default:
      return 'text-secondary-600 bg-secondary-100'
  }
}

/**
 * Get grade label
 */
export function getGradeLabel(grade: number): string {
  switch (grade) {
    case 5:
      return 'Отлично'
    case 4:
      return 'Хорошо'
    case 3:
      return 'Удовлетворительно'
    case 2:
      return 'Неудовлетворительно'
    case 1:
      return 'Неудовлетворительно'
    default:
      return '—'
  }
}

/**
 * Get role label in Russian
 */
export function getRoleLabel(role: string): string {
  const roles: Record<string, string> = {
    director: 'Директор',
    deputy_director: 'Заместитель директора',
    head_teacher: 'Завуч',
    accountant: 'Бухгалтер',
    teacher: 'Учитель',
    student: 'Ученик',
    parent: 'Родитель',
  }
  return roles[role] || role
}

/**
 * Get sanction type label
 */
export function getSanctionTypeLabel(type: string): string {
  const types: Record<string, string> = {
    warning: 'Замечание',
    reprimand: 'Выговор',
    severe_reprimand: 'Строгий выговор',
    temporary_ban: 'Временная блокировка',
    access_restriction: 'Ограничение доступа',
    behavior_points: 'Баллы поведения',
    suspension: 'Отстранение',
    other: 'Другое',
  }
  return types[type] || type
}

/**
 * Get homework status label
 */
export function getHomeworkStatusLabel(status: string): string {
  const statuses: Record<string, string> = {
    assigned: 'Назначено',
    in_progress: 'В процессе',
    submitted: 'Сдано',
    graded: 'Оценено',
    overdue: 'Просрочено',
  }
  return statuses[status] || status
}

/**
 * Get notification type label
 */
export function getNotificationTypeLabel(type: string): string {
  const types: Record<string, string> = {
    grade: 'Оценка',
    homework: 'Домашнее задание',
    homework_due: 'Срок сдачи ДЗ',
    homework_graded: 'ДЗ оценено',
    attendance: 'Посещаемость',
    schedule_change: 'Изменение расписания',
    announcement: 'Объявление',
    sanction: 'Санкция',
    message: 'Сообщение',
    system: 'Системное',
  }
  return types[type] || type
}

/**
 * Get notification priority color
 */
export function getPriorityColor(priority: string): string {
  switch (priority) {
    case 'urgent':
      return 'text-red-600 bg-red-100'
    case 'high':
      return 'text-orange-600 bg-orange-100'
    case 'normal':
      return 'text-blue-600 bg-blue-100'
    case 'low':
      return 'text-secondary-600 bg-secondary-100'
    default:
      return 'text-secondary-600 bg-secondary-100'
  }
}

/**
 * Truncate text
 */
export function truncate(text: string, length: number): string {
  if (text.length <= length) return text
  return text.slice(0, length) + '...'
}

/**
 * Generate initials from name
 */
export function getInitials(firstName: string, lastName: string): string {
  return `${firstName[0]}${lastName[0]}`.toUpperCase()
}

/**
 * Format file size
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes'
  const k = 1024
  const sizes = ['Bytes', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

/**
 * Validate email
 */
export function isValidEmail(email: string): boolean {
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return re.test(email)
}

/**
 * Debounce function
 */
export function debounce<T extends (...args: unknown[]) => unknown>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: NodeJS.Timeout | null = null
  return (...args: Parameters<T>) => {
    if (timeout) clearTimeout(timeout)
    timeout = setTimeout(() => func(...args), wait)
  }
}

/**
 * Sleep utility
 */
export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}