/**
 * Users management page (Admin only).
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { usersApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/components/ui/Table'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Input'
import { Modal, ConfirmDialog } from '@/components/ui/Modal'
import { Avatar } from '@/components/ui/Avatar'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { formatDate, getRoleLabel, getRoleLabel as getRoleLabelUtil } from '@/utils'
import { Plus, Filter, Search, Edit, Trash2, Eye, UserPlus, Shield, Key } from 'lucide-react'
import { cn } from '@/utils'

const userSchema = z.object({
  email: z.string().email('Неверный email'),
  username: z.string().min(3, 'Минимум 3 символа').optional(),
  first_name: z.string().min(1, 'Введите имя'),
  last_name: z.string().min(1, 'Введите фамилию'),
  middle_name: z.string().optional(),
  role: z.string().min(1, 'Выберите роль'),
  phone: z.string().optional(),
  date_of_birth: z.string().optional(),
  password: z.string().min(8, 'Минимум 8 символов').optional(),
  is_active: z.boolean().default(true),
})

type UserForm = z.infer<typeof userSchema>

export default function UsersPage() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()

  const [filters, setFilters] = useState({
    role: '',
    search: '',
    is_active: '',
  })
  const [page, setPage] = useState(1)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingUser, setEditingUser] = useState<any>(null)

  // Fetch data
  const { data: usersData, isLoading } = useQuery({
    queryKey: ['users', filters, page],
    queryFn: () => usersApi.list({
      role: filters.role || undefined,
      search: filters.search || undefined,
      is_active: filters.is_active === '' ? undefined : filters.is_active === 'true',
      page,
      page_size: 20,
    }),
  })

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: UserForm) => usersApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      toast.success('Пользователь создан')
      setShowCreateModal(false)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка создания'),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<UserForm> }) => usersApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      toast.success('Пользователь обновлен')
      setEditingUser(null)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка обновления'),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => usersApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] })
      toast.success('Пользователь удален')
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка удаления'),
  })

  const resetPasswordMutation = useMutation({
    mutationFn: ({ id, password }: { id: string; password: string }) => usersApi.resetPassword(id, password),
    onSuccess: () => toast.success('Пароль сброшен'),
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка сброса пароля'),
  })

  const users = usersData?.users || []
  const total = usersData?.total || 0
  const totalPages = usersData?.total_pages || 1

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Управление пользователями</h1>
          <p className="text-secondary-500">Создание, редактирование и удаление пользователей</p>
        </div>
        <Button onClick={() => { setEditingUser(null); setShowCreateModal(true); }}>
          <UserPlus className="h-4 w-4 mr-2" /> Добавить пользователя
        </Button>
      </div>

      {/* Filters */}
      <Card className="mb-4">
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Input
              placeholder="Поиск по имени, email..."
              value={filters.search}
              onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              className="max-w-xs"
            />
            <Select
              label="Роль"
              value={filters.role}
              onChange={(e) => setFilters({ ...filters, role: e.target.value })}
              options={[
                { value: '', label: 'Все роли' },
                { value: 'director', label: 'Директор' },
                { value: 'deputy_director', label: 'Заместитель директора' },
                { value: 'head_teacher', label: 'Завуч' },
                { value: 'accountant', label: 'Бухгалтер' },
                { value: 'teacher', label: 'Учитель' },
                { value: 'student', label: 'Ученик' },
                { value: 'parent', label: 'Родитель' },
              ]}
              className="w-48"
            />
            <Select
              label="Статус"
              value={filters.is_active}
              onChange={(e) => setFilters({ ...filters, is_active: e.target.value })}
              options={[
                { value: '', label: 'Все' },
                { value: 'true', label: 'Активные' },
                { value: 'false', label: 'Неактивные' },
              ]}
              className="w-40"
            />
          </div>
        </CardContent>
      </Card>

      {/* Users table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : users.length === 0 ? (
            <div className="p-8 text-center text-secondary-500">
              Пользователей не найдено
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Пользователь</TableHead>
                  <TableHead>Email</TableHead>
                  <TableHead>Роль</TableHead>
                  <TableHead>Статус</TableHead>
                  <TableHead>Дата регистрации</TableHead>
                  <TableHead>Последний вход</TableHead>
                  <TableHead className="w-40">Действия</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {users.map((u: any) => (
                  <TableRow key={u.id}>
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <Avatar name={u.full_name} size="sm" src={u.avatar_path} />
                        <div>
                          <p className="font-medium text-secondary-900">{u.full_name}</p>
                          {u.username && <p className="text-xs text-secondary-400">@{u.username}</p>}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell>{u.email}</TableCell>
                    <TableCell>
                      <Badge variant={getRoleBadgeVariant(u.role)}>{getRoleLabelUtil(u.role)}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={u.is_active ? 'success' : 'secondary'} size="sm">
                        {u.is_active ? 'Активен' : 'Неактивен'}
                      </Badge>
                    </TableCell>
                    <TableCell>{formatDate(u.created_at, 'dd.MM.yyyy')}</TableCell>
                    <TableCell>{u.last_login ? formatDate(u.last_login, 'dd.MM.yyyy HH:mm') : 'Никогда'}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setEditingUser(u)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => { setEditingUser(u); setShowCreateModal(true); }}>
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button variant="ghost" size="sm" onClick={() => openResetPasswordModal(u)}>
                          <Key className="h-4 w-4 text-primary-600" />
                        </Button>
                        {u.id !== user?.id && (
                          <Button variant="ghost" size="sm" onClick={() => {
                            if (confirm('Удалить этого пользователя?')) {
                              deleteMutation.mutate(u.id)
                            }
                          }}>
                            <Trash2 className="h-4 w-4 text-red-500" />
                          </Button>
                        )}
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <Button variant="outline" size="sm" onClick={() => setPage(p => Math.max(1, p - 1))} disabled={page === 1}>
            Назад
          </Button>
          <span className="px-4 text-sm text-secondary-600">
            Страница {page} из {totalPages} (всего {total})
          </span>
          <Button variant="outline" size="sm" onClick={() => setPage(p => Math.min(totalPages, p + 1))} disabled={page === totalPages}>
            Вперед
          </Button>
        </div>
      )}

      {/* Create/Edit Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => { setShowCreateModal(false); setEditingUser(null); }}
        title={editingUser ? 'Редактировать пользователя' : 'Создать пользователя'}
        size="lg"
      >
        <UserForm
          onSubmit={editingUser ? (data) => updateMutation.mutate({ id: editingUser.id, data }) : createMutation.mutate}
          defaultValues={editingUser ? {
            email: editingUser.email,
            username: editingUser.username,
            first_name: editingUser.first_name,
            last_name: editingUser.last_name,
            middle_name: editingUser.middle_name,
            role: editingUser.role,
            phone: editingUser.phone,
            date_of_birth: editingUser.date_of_birth?.split('T')[0],
            is_active: editingUser.is_active,
          } : {
            role: 'student',
            is_active: true,
          }}
          isLoading={createMutation.isPending || updateMutation.isPending}
          isEditing={!!editingUser}
        />
      </Modal>

      {/* Reset Password Modal */}
      <ResetPasswordModal
        user={editingUser}
        onClose={() => setEditingUser(null)}
        onSubmit={resetPasswordMutation.mutate}
        isLoading={resetPasswordMutation.isPending}
      />
    </div>
  )
}

// User Form Component
function UserForm({ onSubmit, defaultValues, isLoading, isEditing }: any) {
  const { register, handleSubmit, formState: { errors }, watch, setValue } = useForm<UserForm>({
    resolver: zodResolver(userSchema),
    defaultValues: {
      ...defaultValues,
      password: '',
    },
  })

  const roles = [
    { value: 'director', label: 'Директор' },
    { value: 'deputy_director', label: 'Заместитель директора' },
    { value: 'head_teacher', label: 'Завуч' },
    { value: 'accountant', label: 'Бухгалтер' },
    { value: 'teacher', label: 'Учитель' },
    { value: 'student', label: 'Ученик' },
    { value: 'parent', label: 'Родитель' },
  ]

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input label="Email *" error={errors.email?.message} {...register('email')} />
        <Input label="Имя пользователя" error={errors.username?.message} {...register('username')} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <Input label="Имя *" error={errors.first_name?.message} {...register('first_name')} />
        <Input label="Фамилия *" error={errors.last_name?.message} {...register('last_name')} />
        <Input label="Отчество" {...register('middle_name')} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Select
          label="Роль *"
          error={errors.role?.message}
          value={watch('role')}
          onChange={(e) => setValue('role', e.target.value)}
          options={[
            { value: 'director', label: 'Директор' },
            { value: 'deputy_director', label: 'Заместитель директора' },
            { value: 'head_teacher', label: 'Завуч' },
            { value: 'accountant', label: 'Бухгалтер' },
            { value: 'teacher', label: 'Учитель' },
            { value: 'student', label: 'Ученик' },
            { value: 'parent', label: 'Родитель' },
          ]}
        />
        <Input label="Телефон" placeholder="+7 (999) 000-00-00" {...register('phone')} />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Дата рождения"
          type="date"
          {...register('date_of_birth')}
        />
        <label className="flex items-center gap-2 cursor-pointer">
          <input
            type="checkbox"
            className="h-4 w-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
            {...register('is_active')}
          />
          <span className="text-sm text-secondary-600">Активен</span>
        </label>
      </div>

      {!isEditing && (
        <Input
          label="Пароль *"
          type="password"
          placeholder="Минимум 8 символов"
          error={errors.password?.message}
          {...register('password')}
        />
      )}

      {isEditing && (
        <div className="p-3 bg-secondary-50 rounded-lg">
          <p className="text-sm text-secondary-600">
            Оставьте поле пароля пустым, если не хотите его менять.
          </p>
        </div>
      )}

      <div className="flex justify-end gap-3 pt-4 border-t border-secondary-200">
        <Button type="button" variant="secondary" onClick={onClose}>Отмена</Button>
        <Button type="submit" loading={isLoading}>
          {isEditing ? 'Сохранить' : 'Создать'}
        </Button>
      </div>
    </form>
  )
}

// Reset Password Modal
function ResetPasswordModal({ user, onClose, onSubmit, isLoading }: any) {
  const [showModal, setShowModal] = useState(false)
  const { register, handleSubmit, formState: { errors } } = useForm({
    resolver: z.object({
      password: z.string().min(8, 'Минимум 8 символов'),
      confirm_password: z.string(),
    }).refine(data => data.password === data.confirm_password, {
      message: 'Пароли не совпадают',
      path: ['confirm_password'],
    }).transform(data => ({ password: data.password })),
  })

  const openResetPasswordModal = (u: any) => {
    setEditingUser(u)
    setShowModal(true)
  }

  if (!showModal || !user) return null

  return (
    <Modal
      isOpen={showModal}
      onClose={() => { setShowModal(false); onClose(); }}
      title={`Сброс пароля для ${user.full_name}`}
      size="sm"
    >
      <form onSubmit={handleSubmit((data) => { onSubmit({ id: user.id, ...data }); setShowModal(false); })} className="space-y-4">
        <Input
          label="Новый пароль *"
          type="password"
          placeholder="Минимум 8 символов"
          error={errors.password?.message}
          {...register('password')}
        />
        <Input
          label="Подтвердите пароль *"
          type="password"
          placeholder="Повторите пароль"
          error={errors.confirm_password?.message}
          {...register('confirm_password')}
        />
        <div className="flex justify-end gap-3 pt-4 border-t border-secondary-200">
          <Button type="button" variant="secondary" onClick={() => setShowModal(false)}>Отмена</Button>
          <Button type="submit" loading={isLoading}>Сбросить пароль</Button>
        </div>
      </form>
    </Modal>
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