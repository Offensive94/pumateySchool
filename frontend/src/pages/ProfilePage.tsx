/**
 * Profile page - view own profile.
 */

import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Avatar } from '@/components/ui/Avatar'
import { Button } from '@/components/ui/Button'
import { formatDate, getRoleLabel } from '@/utils'
import { User, Mail, Phone, Calendar, MapPin, Shield, Settings, Edit } from 'lucide-react'
import { Link } from 'react-router-dom'
import { cn } from '@/utils'

export default function ProfilePage() {
  const { user } = useAuthStore()

  if (!user) return null

  return (
    <div className="space-y-6 max-w-3xl">
      {/* Profile Header */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col sm:flex-row sm:items-center gap-6">
            <Avatar name={user.full_name} size="xl" src={user.avatar_path} />

            <div className="flex-1 text-center sm:text-left">
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-bold text-secondary-900">{user.full_name}</h1>
                <Badge variant={getRoleBadgeVariant(user.role)} className="text-base px-3 py-1">
                  {getRoleLabel(user.role)}
                </Badge>
                {user.is_verified && (
                  <Badge variant="success" className="text-xs">
                    <Shield className="h-3 w-3 mr-1" /> Верифицирован
                  </Badge>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-4 mt-4 text-secondary-600">
                <span className="flex items-center gap-1">
                  <Mail className="h-4 w-4" />
                  {user.email}
                </span>
                {user.phone && (
                  <span className="flex items-center gap-1">
                    <Phone className="h-4 w-4" />
                    {user.phone}
                  </span>
                )}
                {user.date_of_birth && (
                  <span className="flex items-center gap-1">
                    <Calendar className="h-4 w-4" />
                    {formatDate(user.date_of_birth, 'dd.MM.yyyy')}
                  </span>
                )}
              </div>

              {user.bio && (
                <p className="mt-4 text-secondary-700">{user.bio}</p>
              )}
            </div>

            <div className="flex flex-col sm:flex-row gap-2">
              <Button variant="outline" asChild>
                <Link to="/settings">
                  <Settings className="h-4 w-4 mr-2" /> Настройки
                </Link>
              </Button>
              <Button asChild>
                <Link to="/settings?tab=password">
                  <Edit className="h-4 w-4 mr-2" /> Редактировать профиль
                </Link>
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Info Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <InfoCard
          title="Роль"
          value={getRoleLabel(user.role)}
          icon={<Shield className="h-5 w-5" />}
          color="bg-blue-100 text-blue-600"
        />
        <InfoCard
          title="Статус"
          value={user.is_active ? 'Активен' : 'Неактивен'}
          icon={<User className="h-5 w-5" />}
          color={user.is_active ? 'bg-green-100 text-green-600' : 'bg-secondary-100 text-secondary-600'}
        />
        <InfoCard
          title="Зарегистрирован"
          value={formatDate(user.created_at, 'dd.MM.yyyy')}
          icon={<Calendar className="h-5 w-5" />}
          color="bg-purple-100 text-purple-600"
        />
        <InfoCard
          title="Последний вход"
          value={user.last_login ? formatDate(user.last_login, 'dd.MM.yyyy HH:mm') : 'Никогда'}
          icon={<Shield className="h-5 w-5" />}
          color="bg-orange-100 text-orange-600"
        />
      </div>

      {/* Additional Info */}
      <Card>
        <CardHeader>
          <CardTitle>Дополнительная информация</CardTitle>
        </CardHeader>
        <CardContent>
          <dl className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <dt className="text-sm text-secondary-500">Email</dt>
              <dd className="font-medium text-secondary-900">{user.email}</dd>
            </div>
            <div>
              <dt className="text-sm text-secondary-500">Имя пользователя</dt>
              <dd className="font-medium text-secondary-900">{user.username || 'Не задано'}</dd>
            </div>
            {user.phone && (
              <div>
                <dt className="text-sm text-secondary-500">Телефон</dt>
                <dd className="font-medium text-secondary-900">{user.phone}</dd>
              </div>
            )}
            {user.date_of_birth && (
              <div>
                <dt className="text-sm text-secondary-500">Дата рождения</dt>
                <dd className="font-medium text-secondary-900">{formatDate(user.date_of_birth, 'dd.MM.yyyy')}</dd>
              </div>
            )}
            {user.address && (
              <div className="sm:col-span-2">
                <dt className="text-sm text-secondary-500">Адрес</dt>
                <dd className="font-medium text-secondary-900">{user.address}</dd>
              </div>
            )}
            <div>
              <dt className="text-sm text-secondary-500">Дата регистрации</dt>
              <dd className="font-medium text-secondary-900">{formatDate(user.created_at, 'dd.MM.yyyy HH:mm')}</dd>
            </div>
            <div>
              <dt className="text-sm text-secondary-500">Последний вход</dt>
              <dd className="font-medium text-secondary-900">{user.last_login ? formatDate(user.last_login, 'dd.MM.yyyy HH:mm') : 'Никогда'}</dd>
            </div>
            <div>
              <dt className="text-sm text-secondary-500">Верификация</dt>
              <dd className="font-medium text-secondary-900">{user.is_verified ? 'Подтвержден' : 'Не подтвержден'}</dd>
            </div>
            <div>
              <dt className="text-sm text-secondary-500">Статус</dt>
              <dd className="font-medium text-secondary-900">{user.is_active ? 'Активен' : 'Заблокирован'}</dd>
            </div>
          </dl>
        </CardContent>
      </Card>

      {/* Permissions */}
      <Card>
        <CardHeader>
          <CardTitle>Права доступа</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex flex-wrap gap-2">
            {getPermissions(user.role).map((perm, index) => (
              <Badge key={index} variant="secondary" className="text-xs">
                {perm}
              </Badge>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

function InfoCard({ title, value, icon, color }: any) {
  return (
    <Card>
      <CardContent className="p-4">
        <div className="flex items-center gap-3">
          <div className={cn('p-3 rounded-xl', color)}>
            {icon}
          </div>
          <div>
            <p className="text-sm text-secondary-500">{title}</p>
            <p className="font-semibold text-secondary-900">{value}</p>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

function getRoleBadgeVariant(role: string): Badge['variant'] {
  const variants: Record<string, Badge['variant']> = {
    director: 'danger',
    deputy_director: 'danger',
    head_teacher: 'warning',
    accountant: 'info',
    teacher: 'primary',
    student: 'success',
    parent: 'secondary',
  }
  return variants[role] || 'secondary'
}

function getPermissions(role: string): string[] {
  const permissions: Record<string, string[]> = {
    director: [
      'Управление пользователями',
      'Управление предметами',
      'Управление расписанием',
      'Выдача санкций',
      'Просмотр аудита',
      'Создание объявлений',
      'Экспорт данных',
    ],
    deputy_director: [
      'Управление пользователями',
      'Управление предметами',
      'Управление расписанием',
      'Выдача санкций',
      'Просмотр аудита',
      'Создание объявлений',
    ],
    head_teacher: [
      'Управление пользователями',
      'Управление предметами',
      'Управление расписанием',
      'Выдача санкций',
      'Просмотр аудита',
    ],
    accountant: [
      'Просмотр пользователей',
      'Финансовые отчеты',
    ],
    teacher: [
      'Выставление оценок',
      'Создание ДЗ',
      'Просмотр своих классов',
      'Отметка посещаемости',
      'Выдача санкций своим классам',
    ],
    student: [
      'Просмотр своих оценок',
      'Просмотр ДЗ',
      'Сдача ДЗ',
      'Просмотр расписания',
      'Просмотр своих санкций',
    ],
    parent: [
      'Просмотр оценок детей',
      'Просмотр ДЗ детей',
      'Просмотр расписания детей',
      'Просмотр санкций детей',
      'Общение с учителями',
    ],
  }
  return permissions[role] || []
}