/**
 * Homework page.
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { homeworkApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/components/ui/Table'
import { Badge, StatusBadge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Textarea } from '@/components/ui/Input'
import { Modal } from '@/components/ui/Modal'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { formatDate, formatRelativeTime, getRoleLabel } from '@/utils'
import { Plus, Filter, Search, Download, Edit, Trash2, Eye, FileText, Upload, Clock, AlertCircle, CheckCircle } from 'lucide-react'
import { Link } from 'react-router-dom'

const homeworkSchema = z.object({
  subject_id: z.string().uuid('Выберите предмет'),
  title: z.string().min(1, 'Введите название'),
  description: z.string().min(1, 'Введите описание'),
  due_date: z.string().min(1, 'Выберите дату сдачи'),
  max_grade: z.number().min(1).max(5).default(5),
  class_ids: z.array(z.string().uuid()).min(1, 'Выберите хотя бы один класс'),
})

type HomeworkForm = z.infer<typeof homeworkSchema>

export default function HomeworkPage() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()
  const isTeacher = user?.role === 'teacher' || ['director', 'deputy_director', 'head_teacher'].includes(user?.role || '')
  const isStudent = user?.role === 'student'

  const [filters, setFilters] = useState({
    subject_id: '',
    status: '',
    search: '',
  })

  const [showCreateModal, setShowCreateModal] = useState(false)
  const [viewingHomework, setViewingHomework] = useState<any>(null)

  // Fetch data
  const { data: homeworkData, isLoading } = useQuery({
    queryKey: ['homework', filters, user?.id, user?.role],
    queryFn: () => homeworkApi.list({
      subject_id: filters.subject_id || undefined,
      status_filter: filters.status || undefined,
    }),
    enabled: !!user,
  })

  const { data: subjects } = useQuery({
    queryKey: ['subjects'],
    queryFn: () => homeworkApi.list({}), // Use subjectsApi when available
  })

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: HomeworkForm) => homeworkApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['homework'] })
      toast.success('Домашнее задание создано')
      setShowCreateModal(false)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка создания'),
  })

  const homework = homeworkData || []

  // Student view
  if (isStudent) {
    return <StudentHomeworkView homework={homework} />
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Домашние задания</h1>
          <p className="text-secondary-500">Управление домашними заданиями</p>
        </div>
        {isTeacher && (
          <Button onClick={() => setShowCreateModal(true)}>
            <Plus className="h-4 w-4 mr-2" /> Создать ДЗ
          </Button>
        )}
      </div>

      {/* Filters */}
      <Card className="mb-4">
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Input
              placeholder="Поиск по названию..."
              value={filters.search}
              onChange={(e) => setFilters({ ...filters, search: e.target.value })}
              className="max-w-xs"
            />
            <Select
              label="Предмет"
              value={filters.subject_id}
              onChange={(e) => setFilters({ ...filters, subject_id: e.target.value })}
              options={[
                { value: '', label: 'Все предметы' },
                ...(subjects || []).map((s: any) => ({ value: s.id, label: s.name })),
              ]}
              className="w-48"
            />
            <Select
              label="Статус"
              value={filters.status}
              onChange={(e) => setFilters({ ...filters, status: e.target.value })}
              options={[
                { value: '', label: 'Все' },
                { value: 'assigned', label: 'Назначено' },
                { value: 'in_progress', label: 'В процессе' },
                { value: 'submitted', label: 'Сдано' },
                { value: 'graded', label: 'Оценено' },
                { value: 'overdue', label: 'Просрочено' },
              ]}
              className="w-40"
            />
          </div>
        </CardContent>
      </Card>

      {/* Homework table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : homework.length === 0 ? (
            <div className="p-8 text-center text-secondary-500">
              Домашних заданий не найдено
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Название</TableHead>
                  <TableHead>Предмет</TableHead>
                  <TableHead>Классы</TableHead>
                  <TableHead>Срок сдачи</TableHead>
                  <TableHead>Статус</TableHead>
                  <TableHead>Сдано / Всего</TableHead>
                  <TableHead>Учитель</TableHead>
                  <TableHead className="w-32">Действия</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {homework.map((hw: any) => (
                  <TableRow key={hw.id}>
                    <TableCell>
                      <div>
                        <p className="font-medium text-secondary-900">{hw.title}</p>
                        {hw.description && <p className="text-sm text-secondary-500 line-clamp-1">{hw.description}</p>}
                      </div>
                    </TableCell>
                    <TableCell>{hw.subject?.name}</TableCell>
                    <TableCell>
                      <div className="flex flex-wrap gap-1">
                        {hw.classes?.map((c: any) => (
                          <Badge key={c.id} variant="secondary" size="sm">{c.name}</Badge>
                        ))}
                      </div>
                    </TableCell>
                    <TableCell>
                      <div>
                        <p>{formatDate(hw.due_date, 'dd.MM.yyyy HH:mm')}</p>
                        <p className="text-xs text-secondary-400">{formatRelativeTime(hw.due_date)}</p>
                      </div>
                    </TableCell>
                    <TableCell>
                      <StatusBadge status={hw.status} type="homework" />
                    </TableCell>
                    <TableCell>
                      {hw.submissions_count || 0} / {hw.classes?.reduce((sum: number, c: any) => sum + (c.students_count || 0), 0) || 0}
                    </TableCell>
                    <TableCell>{hw.teacher?.full_name}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setViewingHomework(hw)}>
                          <Eye className="h-4 w-4" />
                        </Button>
                        {isTeacher && hw.teacher_id === user?.id && (
                          <>
                            <Button variant="ghost" size="sm">
                              <Edit className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm" onClick={() => {
                              if (confirm('Удалить это задание?')) {
                                // deleteMutation.mutate(hw.id)
                              }
                            }}>
                              <Trash2 className="h-4 w-4 text-red-500" />
                            </Button>
                          </>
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
        title="Создать домашнее задание"
        size="lg"
      >
        <HomeworkForm onSubmit={createMutation.mutate} isLoading={createMutation.isPending} />
      </Modal>

      {/* View Modal */}
      <Modal
        isOpen={!!viewingHomework}
        onClose={() => setViewingHomework(null)}
        title={viewingHomework?.title}
        size="xl"
      >
        {viewingHomework && <HomeworkDetailView homework={viewingHomework} onClose={() => setViewingHomework(null)} />}
      </Modal>
    </div>
  )
}

// Student Homework View
function StudentHomeworkView({ homework }: { homework: any[] }) {
  const pending = homework.filter((h: any) => h.status !== 'graded')
  const completed = homework.filter((h: any) => h.status === 'graded')

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-secondary-900">Мои домашние задания</h1>
        <p className="text-secondary-500">Просмотр и сдача заданий</p>
      </div>

      {pending.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertCircle className="h-5 w-5 text-orange-500" />
              К сдаче ({pending.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {pending.map((hw: any) => (
                <div key={hw.id} className="flex items-center justify-between p-4 bg-secondary-50 rounded-lg">
                  <div className="flex-1">
                    <p className="font-medium text-secondary-900">{hw.title}</p>
                    <p className="text-sm text-secondary-500">{hw.subject?.name} • Сдать до {formatDate(hw.due_date, 'dd.MM.yyyy HH:mm')}</p>
                  </div>
                  <Button size="sm" asChild>
                    <Link to={`/homework/${hw.id}`}>Сдать</Link>
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {completed.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <CheckCircle className="h-5 w-5 text-green-500" />
              Сданные ({completed.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {completed.map((hw: any) => (
                <div key={hw.id} className="flex items-center justify-between p-4 bg-secondary-50 rounded-lg">
                  <div className="flex-1">
                    <p className="font-medium text-secondary-900">{hw.title}</p>
                    <p className="text-sm text-secondary-500">{hw.subject?.name} • Оценка: {hw.my_grade || '-'}</p>
                  </div>
                  <Button variant="ghost" size="sm" asChild>
                    <Link to={`/homework/${hw.id}`}>Посмотреть</Link>
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {homework.length === 0 && (
        <Card>
          <CardContent className="p-8 text-center text-secondary-500">
            У вас нет домашних заданий
          </CardContent>
        </Card>
      )}
    </div>
  )
}

// Homework Detail View
function HomeworkDetailView({ homework, onClose }: { homework: any; onClose: () => void }) {
  return (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-semibold text-secondary-900">{homework.title}</h3>
        <p className="text-secondary-600 mt-1">{homework.description}</p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="p-3 bg-secondary-50 rounded-lg">
          <p className="text-sm text-secondary-500">Предмет</p>
          <p className="font-medium">{homework.subject?.name}</p>
        </div>
        <div className="p-3 bg-secondary-50 rounded-lg">
          <p className="text-sm text-secondary-500">Срок сдачи</p>
          <p className="font-medium">{formatDate(homework.due_date, 'dd.MM.yyyy HH:mm')}</p>
        </div>
        <div className="p-3 bg-secondary-50 rounded-lg">
          <p className="text-sm text-secondary-500">Макс. оценка</p>
          <p className="font-medium">{homework.max_grade}</p>
        </div>
      </div>

      <div className="p-3 bg-secondary-50 rounded-lg">
        <p className="text-sm text-secondary-500">Классы</p>
        <div className="flex flex-wrap gap-1 mt-1">
          {homework.classes?.map((c: any) => (
            <Badge key={c.id} variant="secondary">{c.name}</Badge>
          ))}
        </div>
      </div>

      {homework.attachment_path && (
        <div className="flex items-center gap-2 p-3 bg-secondary-50 rounded-lg">
          <FileText className="h-5 w-5 text-secondary-500" />
          <a href={homework.attachment_path} target="_blank" rel="noopener noreferrer" className="text-primary-600 hover:underline">
            Вложение: {homework.attachment_path.split('/').pop()}
          </a>
        </div>
      )}

      {homework.submissions && homework.submissions.length > 0 && (
        <div>
          <h4 className="font-medium text-secondary-900 mb-3">Сданные работы ({homework.submissions.length})</h4>
          <div className="space-y-2">
            {homework.submissions.map((sub: any) => (
              <div key={sub.id} className="p-3 bg-secondary-50 rounded-lg">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium">{sub.student?.full_name}</p>
                    <p className="text-sm text-secondary-500">
                      Сдано: {formatDate(sub.submitted_at, 'dd.MM.yyyy HH:mm')}
                      {sub.is_late && <Badge variant="warning" size="sm" className="ml-2">Опоздание</Badge>}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {sub.attachment_path && (
                      <a href={sub.attachment_path} target="_blank" className="text-primary-600 hover:underline text-sm">
                        <FileText className="h-4 w-4 inline mr-1" /> Файл
                      </a>
                    )}
                    {sub.grade && (
                      <GradeBadge grade={sub.grade.grade_value} size="sm" />
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

// Homework Form Component
function HomeworkForm({ onSubmit, isLoading }: { onSubmit: (data: HomeworkForm) => void; isLoading: boolean }) {
  const { register, handleSubmit, formState: { errors }, watch, setValue } = useForm<HomeworkForm>({
    resolver: zodResolver(homeworkSchema),
    defaultValues: {
      max_grade: 5,
      due_date: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString().slice(0, 16),
      class_ids: [],
    },
  })

  // Mock data
  const subjects = [
    { id: '1', name: 'Математика' },
    { id: '2', name: 'Русский язык' },
    { id: '3', name: 'Физика' },
    { id: '4', name: 'Химия' },
  ]

  const classes = [
    { id: '1', name: '10А', students_count: 25 },
    { id: '2', name: '10Б', students_count: 23 },
    { id: '3', name: '11А', students_count: 20 },
  ]

  const watchedClasses = watch('class_ids')

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <Select
        label="Предмет *"
        error={errors.subject_id?.message}
        value={watch('subject_id')}
        onChange={(e) => setValue('subject_id', e.target.value)}
        options={subjects.map(s => ({ value: s.id, label: s.name }))}
        placeholder="Выберите предмет"
      />

      <Input label="Название *" placeholder="Например: Домашнее задание №5" error={errors.title?.message} {...register('title')} />
      <Textarea label="Описание *" placeholder="Описание задания..." error={errors.description?.message} {...register('description')} />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Срок сдачи *"
          type="datetime-local"
          error={errors.due_date?.message}
          {...register('due_date')}
        />
        <Input
          label="Макс. оценка"
          type="number"
          min={1}
          max={5}
          {...register('max_grade', { valueAsNumber: true })}
        />
      </div>

      <div>
        <label className="block text-sm font-medium text-secondary-700 mb-2">Классы *</label>
        <div className="flex flex-wrap gap-2">
          {classes.map((c) => (
            <label key={c.id} className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg border cursor-pointer hover:bg-secondary-50 transition-colors">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                checked={watchedClasses.includes(c.id)}
                onChange={(e) => {
                  if (e.target.checked) {
                    setValue('class_ids', [...watchedClasses, c.id], { shouldValidate: true })
                  } else {
                    setValue('class_ids', watchedClasses.filter((id: string) => id !== c.id), { shouldValidate: true })
                  }
                }}
              />
              <span className="text-sm">{c.name} ({c.students_count} учеников)</span>
            </label>
          ))}
        </div>
        {errors.class_ids && <p className="mt-1 text-sm text-red-600">{errors.class_ids.message}</p>}
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-secondary-200">
        <Button type="button" variant="secondary" onClick={onClose}>Отмена</Button>
        <Button type="submit" loading={isLoading}>Создать</Button>
      </div>
    </form>
  )
}

import { AlertCircle, CheckCircle } from 'lucide-react'