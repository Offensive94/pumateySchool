/**
 * Sanctions page.
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { sanctionsApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/components/ui/Table'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Select } from '@/components/ui/Input'
import { Modal, ConfirmDialog } from '@/components/ui/Modal'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { formatDate, getSanctionTypeLabel, getRoleLabel } from '@/utils'
import { Plus, Filter, Search, Edit, Trash2, Eye, AlertTriangle, CheckCircle, AlertCircle } from 'lucide-react'

const sanctionSchema = z.object({
  student_id: z.string().uuid('Выберите ученика'),
  sanction_type: z.string().min(1, 'Выберите тип санкции'),
  reason: z.string().min(1, 'Введите причину'),
  description: z.string().optional(),
  behavior_points: z.number().min(0).default(0),
  valid_until: z.string().optional(),
})

type SanctionForm = z.infer<typeof sanctionSchema>

export default function SanctionsPage() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()
  const isAdmin = ['director', 'deputy_director', 'head_teacher'].includes(user?.role || '')
  const isTeacher = user?.role === 'teacher' || isAdmin
  const isStudent = user?.role === 'student'

  const [filters, setFilters] = useState({
    student_id: '',
    sanction_type: '',
    active_only: true,
  })

  const [showCreateModal, setShowCreateModal] = useState(false)
  const [viewingSanction, setViewingSanction] = useState<any>(null)

  // Fetch data
  const { data: sanctionsData, isLoading } = useQuery({
    queryKey: ['sanctions', filters, user?.id, user?.role],
    queryFn: () => sanctionsApi.list({
      student_id: filters.student_id || undefined,
      sanction_type: filters.sanction_type || undefined,
      active_only: filters.active_only,
    }),
    enabled: !!user,
  })

  const { data: students } = useQuery({
    queryKey: ['students'],
    queryFn: () => sanctionsApi.list({}), // Use usersApi when available
  })

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: SanctionForm) => sanctionsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sanctions'] })
      toast.success('Санкция выдана')
      setShowCreateModal(false)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка создания'),
  })

  const resolveMutation = useMutation({
    mutationFn: (id: string) => sanctionsApi.resolve(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sanctions'] })
      toast.success('Санкция снята')
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка'),
  })

  const sanctions = sanctionsData || []

  // Student view
  if (isStudent) {
    return <StudentSanctionsView sanctions={sanctions} />
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Санкции</h1>
          <p className="text-secondary-500">Управление санкциями и замечаниями</p>
        </div>
        {(isTeacher || isAdmin) && (
          <Button onClick={() => setShowCreateModal(true)}>
            <Plus className="h-4 w-4 mr-2" /> Выдать санкцию
          </Button>
        )}
      </div>

      {/* Filters */}
      <Card className="mb-4">
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Select
              label="Ученик"
              value={filters.student_id}
              onChange={(e) => setFilters({ ...filters, student_id: e.target.value })}
              options={[
                { value: '', label: 'Все ученики' },
                ...(students || []).map((s: any) => ({ value: s.id, label: s.full_name })),
              ]}
              className="w-64"
            />
            <Select
              label="Тип санкции"
              value={filters.sanction_type}
              onChange={(e) => setFilters({ ...filters, sanction_type: e.target.value })}
              options={[
                { value: '', label: 'Все типы' },
                { value: 'warning', label: 'Замечание' },
                { value: 'reprimand', label: 'Выговор' },
                { value: 'severe_reprimand', label: 'Строгий выговор' },
                { value: 'temporary_ban', label: 'Временная блокировка' },
                { value: 'behavior_points', label: 'Баллы поведения' },
              ]}
              className="w-48"
            />
            <label className="flex items-center gap-2 cursor-pointer mt-6">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                checked={filters.active_only}
                onChange={(e) => setFilters({ ...filters, active_only: e.target.checked })}
              />
              <span className="text-sm text-secondary-600">Только активные</span>
            </label>
          </div>
        </CardContent>
      </Card>

      {/* Sanctions table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : sanctions.length === 0 ? (
            <div className="p-8 text-center text-secondary-500">
              Санкций не найдено
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Ученик</TableHead>
                  <TableHead>Тип</TableHead>
                  <TableHead>Причина</TableHead>
                  <TableHead>Баллы</TableHead>
                  <TableHead>Выдал</TableHead>
                  <TableHead>Дата</TableHead>
                  <TableHead>Действует до</TableHead>
                  <TableHead>Статус</TableHead>
                  <TableHead className="w-40">Действия</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {sanctions.map((sanction: any) => (
                  <TableRow key={sanction.id}>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Avatar name={sanction.student?.full_name} size="sm" />
                        <span>{sanction.student?.full_name}</span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={getSanctionColor(sanction.sanction_type)}
                        size="sm"
                      >
                        {getSanctionTypeLabel(sanction.sanction_type)}
                      </Badge>
                    </TableCell>
                    <TableCell className="max-w-[200px] truncate" title={sanction.reason}>
                      {sanction.reason}
                    </TableCell>
                    <TableCell>
                      {sanction.behavior_points > 0 && (
                        <Badge variant="warning" size="sm">{sanction.behavior_points}</Badge>
                      )}
                    </TableCell>
                    <TableCell>{sanction.issued_by_user?.full_name}</TableCell>
                    <TableCell>{formatDate(sanction.created_at, 'dd.MM.yyyy')}</TableCell>
                    <TableCell>
                      {sanction.valid_until ? formatDate(sanction.valid_until, 'dd.MM.yyyy') : 'Бессрочно'}
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={sanction.is_active ? 'success' : 'secondary'}
                        size="sm"
                      >
                        {sanction.is_active ? 'Активна' : 'Снята'}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setViewingSanction(sanction)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        {sanction.is_active && (isAdmin || (isTeacher && sanction.issued_by === user?.id)) && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              if (confirm('Снять эту санкцию?')) {
                                resolveMutation.mutate(sanction.id)
                              }
                            }}
                          >
                            <CheckCircle className="h-4 w-4 text-green-500" />
                          </Button>
                        )}
                        {isAdmin && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              if (confirm('Удалить эту санкцию навсегда?')) {
                                // deleteMutation.mutate(sanction.id)
                              }
                            }}
                          >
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

      {/* Create Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Выдать санкцию"
        size="lg"
      >
        <SanctionForm onSubmit={createMutation.mutate} isLoading={createMutation.isPending} />
      </Modal>

      {/* View Modal */}
      <Modal
        isOpen={!!viewingSanction}
        onClose={() => setViewingSanction(null)}
        title="Детали санкции"
        size="lg"
      >
        {viewingSanction && <SanctionDetailView sanction={viewingSanction} onClose={() => setViewingSanction(null)} />}
      </Modal>
    </div>
  )
}

// Student View
function StudentSanctionsView({ sanctions }: { sanctions: any[] }) {
  const active = sanctions.filter(s => s.is_active)
  const resolved = sanctions.filter(s => !s.is_active)

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-secondary-900">Мои санкции</h1>
        <p className="text-secondary-500">История замечаний и санкций</p>
      </div>

      {active.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-orange-500" />
              Активные санкции ({active.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {active.map((s: any) => (
                <div key={s.id} className="p-4 bg-orange-50 border border-orange-200 rounded-lg">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <Badge variant={getSanctionColor(s.sanction_type)}>{getSanctionTypeLabel(s.sanction_type)}</Badge>
                        {s.behavior_points > 0 && <Badge variant="warning" size="sm">{s.behavior_points} баллов</Badge>}
                      </div>
                      <p className="text-secondary-700">{s.reason}</p>
                      <p className="text-sm text-secondary-500 mt-1">
                        Выдал: {s.issued_by_user?.full_name} • {formatDate(s.created_at, 'dd.MM.yyyy')}
                        {s.valid_until && ` • Действует до: ${formatDate(s.valid_until, 'dd.MM.yyyy')}`}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {resolved.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5 text-green-500" />
              Снятые санкции ({resolved.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {resolved.map((s: any) => (
                <div key={s.id} className="p-4 bg-green-50 border border-green-200 rounded-lg">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <Badge variant="secondary">{getSanctionTypeLabel(s.sanction_type)}</Badge>
                        <Badge variant="success" size="sm">Снята</Badge>
                      </div>
                      <p className="text-secondary-700 line-through">{s.reason}</p>
                      <p className="text-sm text-secondary-500 mt-1">
                        Снята: {s.revoked_by_user?.full_name || 'Администрация'} • {formatDate(s.revoked_at || s.updated_at, 'dd.MM.yyyy')}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {sanctions.length === 0 && (
        <Card>
          <CardContent className="p-8 text-center text-secondary-500">
            У вас нет санкций. Так держать!
          </CardContent>
        </Card>
      )}
    </div>
  )
}

// Sanction Detail View
function SanctionDetailView({ sanction, onClose }: { sanction: any; onClose: () => void }) {
  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3 p-4 bg-secondary-50 rounded-lg">
        <Badge variant={getSanctionColor(sanction.sanction_type)} className="text-base px-4 py-2">
          {getSanctionTypeLabel(sanction.sanction_type)}
        </Badge>
        <Badge variant={sanction.is_active ? 'success' : 'secondary'} className="text-base px-4 py-2">
          {sanction.is_active ? 'Активна' : 'Снята'}
        </Badge>
        {sanction.behavior_points > 0 && (
          <Badge variant="warning" className="text-base px-4 py-2">
            {sanction.behavior_points} баллов
          </Badge>
        )}
      </div>

      <div className="space-y-4">
        <div className="p-3 bg-secondary-50 rounded-lg">
          <p className="text-sm text-secondary-500">Причина</p>
          <p className="font-medium">{sanction.reason}</p>
        </div>

        {sanction.description && (
          <div className="p-3 bg-secondary-50 rounded-lg">
            <p className="text-sm text-secondary-500">Описание</p>
            <p className="font-medium">{sanction.description}</p>
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div className="p-3 bg-secondary-50 rounded-lg">
            <p className="text-sm text-secondary-500">Ученик</p>
            <p className="font-medium">{sanction.student?.full_name}</p>
          </div>
          <div className="p-3 bg-secondary-50 rounded-lg">
            <p className="text-sm text-secondary-500">Выдал</p>
            <p className="font-medium">{sanction.issued_by_user?.full_name}</p>
          </div>
          <div className="p-3 bg-secondary-50 rounded-lg">
            <p className="text-sm text-secondary-500">Дата выдачи</p>
            <p className="font-medium">{formatDate(sanction.created_at, 'dd.MM.yyyy HH:mm')}</p>
          </div>
          <div className="p-3 bg-secondary-50 rounded-lg">
            <p className="text-sm text-secondary-500">Действует до</p>
            <p className="font-medium">{sanction.valid_until ? formatDate(sanction.valid_until, 'dd.MM.yyyy') : 'Бессрочно'}</p>
          </div>
        </div>

        {!sanction.is_active && (
          <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
            <p className="text-sm text-green-700 font-medium">Санкция снята</p>
            <p className="text-green-600">
              Снял: {sanction.revoked_by_user?.full_name || 'Администрация'} • {formatDate(sanction.revoked_at, 'dd.MM.yyyy HH:mm')}
            </p>
            {sanction.revoke_reason && <p className="text-green-600 mt-1">Причина: {sanction.revoke_reason}</p>}
          </div>
        )}
      </div>
    </div>
  )
}

// Sanction Form Component
function SanctionForm({ onSubmit, isLoading }: { onSubmit: (data: SanctionForm) => void; isLoading: boolean }) {
  const { register, handleSubmit, formState: { errors }, watch, setValue } = useForm<SanctionForm>({
    resolver: zodResolver(sanctionSchema),
    defaultValues: {
      sanction_type: 'warning',
      behavior_points: 0,
    },
  })

  // Mock data
  const students = [
    { id: '1', full_name: 'Иванов Иван Иванович', class: '10А' },
    { id: '2', full_name: 'Петров Петр Петрович', class: '10А' },
    { id: '3', full_name: 'Сидорова Мария Сергеевна', class: '10Б' },
  ]

  const sanctionTypes = [
    { value: 'warning', label: 'Замечание' },
    { value: 'reprimand', label: 'Выговор' },
    { value: 'severe_reprimand', label: 'Строгий выговор' },
    { value: 'temporary_ban', label: 'Временная блокировка' },
    { value: 'behavior_points', label: 'Баллы поведения' },
    { value: 'suspension', label: 'Отстранение' },
  ]

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <Select
        label="Ученик *"
        error={errors.student_id?.message}
        value={watch('student_id')}
        onChange={(e) => setValue('student_id', e.target.value)}
        options={students.map(s => ({ value: s.id, label: `${s.full_name} (${s.class})` }))}
        placeholder="Выберите ученика"
      />

      <Select
        label="Тип санкции *"
        error={errors.sanction_type?.message}
        value={watch('sanction_type')}
        onChange={(e) => setValue('sanction_type', e.target.value)}
        options={sanctionTypes}
      />

      <Input label="Причина *" placeholder="Нарушение дисциплины, прогулы и т.д." error={errors.reason?.message} {...register('reason')} />
      <Textarea label="Описание" placeholder="Подробности..." {...register('description')} />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Баллы поведения"
          type="number"
          min={0}
          error={errors.behavior_points?.message}
          {...register('behavior_points', { valueAsNumber: true })}
        />
        <Input
          label="Действует до"
          type="datetime-local"
          {...register('valid_until')}
        />
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-secondary-200">
        <Button type="button" variant="secondary" onClick={onClose}>Отмена</Button>
        <Button type="submit" loading={isLoading}>Выдать</Button>
      </div>
    </form>
  )
}

function getSanctionColor(type: string): Badge['variant'] {
  const colors: Record<string, Badge['variant']> = {
    warning: 'info',
    reprimand: 'warning',
    severe_reprimand: 'danger',
    temporary_ban: 'danger',
    access_restriction: 'warning',
    behavior_points: 'info',
    suspension: 'danger',
    other: 'secondary',
  }
  return colors[type] || 'secondary'
}