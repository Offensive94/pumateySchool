/**
 * Dashboard page - role-based.
 */

import { useAuthStore } from '@/store/auth'
import { cn } from '@/utils'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Avatar } from '@/components/ui/Avatar'
import { Button } from '@/components/ui/Button'
import { layoutDashboard, BookOpen, Calendar, ClipboardList, Award, Users, Bell, TrendingUp, AlertCircle, CheckCircle, UserPlus } from 'lucide-react'
import { Link } from 'react-router-dom'

interface StatCardProps {
  title: string
  value: string | number
  icon: React.ReactNode
  color: string
  trend?: string
  href?: string
}

const StatCard = ({ title, value, icon, color, trend, href }: StatCardProps) => (
  <Card>
    <CardContent className="p-6">
      {href && <Link to={href} className="block" />}
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm font-medium text-secondary-500">{title}</p>
          <p className="text-3xl font-bold text-secondary-900 mt-1">{value}</p>
          {trend && <p className="text-sm text-green-600 mt-1">{trend}</p>}
        </div>
        <div className={cn('p-3 rounded-xl', color)}>
          {icon}
        </div>
      </div>
      {href && <Link to={href} className="block" />}
    </CardContent>
  </Card>
)

interface QuickActionProps {
  label: string
  href: string
  icon: React.ReactNode
  color: string
}

const QuickAction = ({ label, href, icon, color }: QuickActionProps) => (
  <Link to={href} className="block">
    <Card className="hover:shadow-md transition-shadow cursor-pointer h-full">
      <CardContent className="p-6 text-center">
        <div className={cn('inline-flex items-center justify-center p-3 rounded-xl mb-3', color)}>
          {icon}
        </div>
        <p className="font-medium text-secondary-900">{label}</p>
      </CardContent>
    </Card>
  </Link>
)

export default function DashboardPage() {
  const { user } = useAuthStore()

  if (!user) return null

  const isAdmin = ['director', 'deputy_director', 'head_teacher'].includes(user.role)
  const isTeacher = user.role === 'teacher' || isAdmin
  const isStudent = user.role === 'student'
  const isParent = user.role === 'parent'

  // Mock data - replace with actual API calls
  const adminStats = [
    { title: 'Учеников', value: '1,234', icon: <Users className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600', trend: '+12% за месяц', href: '/users' },
    { title: 'Учителей', value: '89', icon: <UserPlus className="h-6 w-6" />, color: 'bg-green-100 text-green-600', trend: '+3 за месяц', href: '/users' },
    { title: 'Оценок за неделю', value: '2,456', icon: <TrendingUp className="h-6 w-6" />, color: 'bg-purple-100 text-purple-600', trend: '+8%', href: '/grades' },
    { title: 'Активных санкций', value: '23', icon: <AlertCircle className="h-6 w-6" />, color: 'bg-red-100 text-red-600', trend: '-5', href: '/sanctions' },
  ]

  const teacherStats = [
    { title: 'Моих классов', value: '4', icon: <Users className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600', href: '/grades' },
    { title: 'Предметов', value: '3', icon: <BookOpen className="h-6 w-6" />, color: 'bg-green-100 text-green-600', href: '/grades' },
    { title: 'Оценок выставлено', value: '156', icon: <TrendingUp className="h-6 w-6" />, color: 'bg-purple-100 text-purple-600', href: '/grades' },
    { title: 'ДЗ на проверке', value: '23', icon: <ClipboardList className="h-6 w-6" />, color: 'bg-orange-100 text-orange-600', href: '/homework' },
  ]

  const studentStats = [
    { title: 'Средний балл', value: '4.3', icon: <TrendingUp className="h-6 w-6" />, color: 'bg-green-100 text-green-600', href: '/grades' },
    { title: 'ДЗ к сдаче', value: '5', icon: <ClipboardList className="h-6 w-6" />, color: 'bg-orange-100 text-orange-600', href: '/homework' },
    { title: 'Оценок за неделю', value: '8', icon: <BookOpen className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600', href: '/grades' },
    { title: 'Активных санкций', value: '0', icon: <CheckCircle className="h-6 w-6" />, color: 'bg-green-100 text-green-600', href: '/sanctions' },
  ]

  const adminActions = [
    { label: 'Добавить ученика', href: '/users/create', icon: <UserPlus className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600' },
    { label: 'Создать расписание', href: '/schedule/create', icon: <Calendar className="h-6 w-6" />, color: 'bg-green-100 text-green-600' },
    { label: 'Выдать санкцию', href: '/sanctions/create', icon: <Award className="h-6 w-6" />, color: 'bg-red-100 text-red-600' },
    { label: 'Объявление', href: '/notifications/announcements/create', icon: <Bell className="h-6 w-6" />, color: 'bg-purple-100 text-purple-600' },
  ]

  const teacherActions = [
    { label: 'Выставить оценки', href: '/grades/create', icon: <TrendingUp className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600' },
    { label: 'Создать ДЗ', href: '/homework/create', icon: <ClipboardList className="h-6 w-6" />, color: 'bg-green-100 text-green-600' },
    { label: 'Мои классы', href: '/grades', icon: <Users className="h-6 w-6" />, color: 'bg-purple-100 text-purple-600' },
    { label: 'Расписание', href: '/schedule', icon: <Calendar className="h-6 w-6" />, color: 'bg-orange-100 text-orange-600' },
  ]

  const studentActions = [
    { label: 'Мой дневник', href: '/grades', icon: <BookOpen className="h-6 w-6" />, color: 'bg-blue-100 text-blue-600' },
    { label: 'Домашние задания', href: '/homework', icon: <ClipboardList className="h-6 w-6" />, color: 'bg-green-100 text-green-600' },
    { label: 'Расписание', href: '/schedule', icon: <Calendar className="h-6 w-6" />, color: 'bg-purple-100 text-purple-600' },
    { label: 'Уведомления', href: '/notifications', icon: <Bell className="h-6 w-6" />, color: 'bg-orange-100 text-orange-600' },
  ]

  const stats = isAdmin ? adminStats : isTeacher ? teacherStats : studentStats
  const actions = isAdmin ? adminActions : isTeacher ? teacherActions : studentActions

  return (
    <div className="space-y-6">
      {/* Welcome header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">
            Добро пожаловать, {user.first_name}!
          </h1>
          <p className="text-secondary-500">
            {getRoleLabel(user.role)} • {isAdmin ? 'Панель управления' : isTeacher ? 'Кабинет учителя' : 'Личный кабинет'}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="primary">{getRoleLabel(user.role)}</Badge>
        </div>
      </div>

      {/* Stats grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat, index) => (
          <StatCard key={index} {...stat} />
        ))}
      </div>

      {/* Quick actions */}
      <div>
        <h2 className="text-lg font-semibold text-secondary-900 mb-4">Быстрые действия</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {actions.map((action, index) => (
            <QuickAction key={index} {...action} />
          ))}
        </div>
      </div>

      {/* Recent activity / notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Последние уведомления</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-start gap-3 p-3 bg-secondary-50 rounded-lg">
                <div className="p-2 bg-blue-100 rounded-lg text-blue-600">
                  <TrendingUp className="h-4 w-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-secondary-900">Новая оценка по Математике</p>
                  <p className="text-sm text-secondary-500">Получена оценка 5 от Иванова И.И.</p>
                  <p className="text-xs text-secondary-400 mt-1">10 минут назад</p>
                </div>
              </div>
              <div className="flex items-start gap-3 p-3 bg-secondary-50 rounded-lg">
                <div className="p-2 bg-orange-100 rounded-lg text-orange-600">
                  <ClipboardList className="h-4 w-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-secondary-900">Новое домашнее задание</p>
                  <p className="text-sm text-secondary-500">Физика: задачи 1-10 стр. 45</p>
                  <p className="text-xs text-secondary-400 mt-1">1 час назад</p>
                </div>
              </div>
              <div className="text-center pt-2">
                <Button variant="ghost" size="sm" asChild>
                  <Link to="/notifications">Все уведомления</Link>
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Ближайшие события</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-lg">
                <div className="h-10 w-10 rounded-lg bg-primary-100 flex items-center justify-center text-primary-600 font-bold">
                  25
                </div>
                <div>
                  <p className="font-medium text-secondary-900">Родительское собрание</p>
                  <p className="text-sm text-secondary-500">25 ноября, 18:00</p>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-lg">
                <div className="h-10 w-10 rounded-lg bg-green-100 flex items-center justify-center text-green-600 font-bold">
                  28
                </div>
                <div>
                  <p className="font-medium text-secondary-900">Контрольная по Алгебре</p>
                  <p className="text-sm text-secondary-500">28 ноября, 10:00</p>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 bg-secondary-50 rounded-lg">
                <div className="h-10 w-10 rounded-lg bg-orange-100 flex items-center justify-center text-orange-600 font-bold">
                  01
                </div>
                <div>
                  <p className="font-medium text-secondary-900">Каникулы</p>
                  <p className="text-sm text-secondary-500">1 декабря - 10 декабря</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

function getRoleLabel(role: string): string {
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