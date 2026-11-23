/**
 * Grades page.
 */

import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { gradesApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/components/ui/Table'
import { Badge, GradeBadge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Input'
import { Modal, ConfirmDialog } from '@/components/ui/Modal'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { toast } from 'sonner'
import { formatDate, getGradeLabel, getRoleLabel } from '@/utils'
import { Plus, Filter, Search, Download, Edit, Trash2, Eye } from 'lucide-react'
import { Link } from 'react-router-dom'

const gradeSchema = z.object({
  student_id: z.string().uuid('Выберите ученика'),
  subject_id: z.string().uuid('Выберите предмет'),
  grade_value: z.number().min(1).max(5),
  grade_type: z.string(),
  topic: z.string().optional(),
  comment: z.string().optional(),
  grade_date: z.string(),
  weight: z.number().min(0.1).max(10).default(1),
})

type GradeForm = z.infer<typeof gradeSchema>

export default function GradesPage() {
  const { user } = useAuthStore()
  const queryClient = useQueryClient()
  const isTeacher = user?.role === 'teacher' || ['director', 'deputy_director', 'head_teacher'].includes(user?.role || '')
  const isStudent = user?.role === 'student'

  const [filters, setFilters] = useState({
    subject_id: '',
    student_id: '',
    grade_type: '',
    date_from: '',
    date_to: '',
    search: '',
  })

  const [showCreateModal, setShowCreateModal] = useState(false)
  const [editingGrade, setEditingGrade] = useState<any>(null)

  // Fetch data
  const { data: gradesData, isLoading } = useQuery({
    queryKey: ['grades', filters, user?.id, user?.role],
    queryFn: () => gradesApi.list({
      subject_id: filters.subject_id || undefined,
      student_id: filters.student_id || undefined,
      grade_type: filters.grade_type || undefined,
      date_from: filters.date_from || undefined,
      date_to: filters.date_to || undefined,
    }),
    enabled: !!user,
  })

  const { data: subjects } = useQuery({
    queryKey: ['subjects'],
    queryFn: () => gradesApi.list({}), // Use subjectsApi when available
  })

  // Mutations
  const createMutation = useMutation({
    mutationFn: (data: GradeForm) => gradesApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['grades'] })
      toast.success('Оценка создана')
      setShowCreateModal(false)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка создания'),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<GradeForm> }) => gradesApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['grades'] })
      toast.success('Оценка обновлена')
      setEditingGrade(null)
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка обновления'),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => gradesApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['grades'] })
      toast.success('Оценка удалена')
    },
    onError: (error: any) => toast.error(error.response?.data?.detail || 'Ошибка удаления'),
  })

  const handleSubmit = (data: GradeForm) => {
    if (editingGrade) {
      updateMutation.mutate({ id: editingGrade.id, data })
    } else {
      createMutation.mutate(data)
    }
  }

  const openEditModal = (grade: any) => {
    setEditingGrade(grade)
    setShowCreateModal(true)
  }

  const handleDelete = (id: string) => {
    if (confirm('Удалить эту оценку?')) {
      deleteMutation.mutate(id)
    }
  }

  const grades = gradesData || []

  // For students, show diary view
  if (isStudent) {
    return <StudentDiary grades={grades} />
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Оценки</h1>
          <p className="text-secondary-500">Управление оценками учеников</p>
        </div>
        {isTeacher && (
          <Button onClick={() => { setEditingGrade(null); setShowCreateModal(true); }}>
            <Plus className="h-4 w-4 mr-2" /> Выставить оценку
          </Button>
        )}
      </div>

      {/* Filters */}
      <Card className="mb-4">
        <CardContent className="p-4">
          <div className="flex flex-col sm:flex-row gap-4">
            <Input
              placeholder="Поиск по ученику, предмету..."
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
              label="Тип оценки"
              value={filters.grade_type}
              onChange={(e) => setFilters({ ...filters, grade_type: e.target.value })}
              options={[
                { value: '', label: 'Все типы' },
                { value: 'homework', label: 'Домашняя работа' },
                { value: 'classwork', label: 'Классная работа' },
                { value: 'test', label: 'Контрольная' },
                { value: 'exam', label: 'Экзамен' },
              ]}
              className="w-48"
            />
            <Input
              type="date"
              label="От"
              value={filters.date_from}
              onChange={(e) => setFilters({ ...filters, date_from: e.target.value })}
              className="w-40"
            />
            <Input
              type="date"
              label="До"
              value={filters.date_to}
              onChange={(e) => setFilters({ ...filters, date_to: e.target.value })}
              className="w-40"
            />
          </div>
        </CardContent>
      </Card>

      {/* Grades table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : grades.length === 0 ? (
            <div className="p-8 text-center text-secondary-500">
              Оценок не найдено
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Ученик</TableHead>
                  <TableHead>Предмет</TableHead>
                  <TableHead>Тип</TableHead>
                  <TableHead>Оценка</TableHead>
                  <TableHead>Тема</TableHead>
                  <TableHead>Дата</TableHead>
                  <TableHead>Учитель</TableHead>
                  <TableHead className="w-32">Действия</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {grades.map((grade: any) => (
                  <TableRow key={grade.id}>
                    <TableCell>
                      <div className="flex items-center gap-2">
                        <Avatar name={grade.student?.full_name} size="sm" />
                        <span>{grade.student?.full_name}</span>
                      </div>
                    </TableCell>
                    <TableCell>{grade.subject?.name}</TableCell>
                    <TableCell>
                      <Badge variant="secondary" size="sm">{grade.grade_type}</Badge>
                    </TableCell>
                    <TableCell>
                      <GradeBadge grade={grade.grade_value} />
                    </TableCell>
                    <TableCell className="max-w-[200px] truncate">{grade.topic || '-'}</TableCell>
                    <TableCell>{formatDate(grade.grade_date)}</TableCell>
                    <TableCell>{grade.teacher?.full_name}</TableCell>
                    <TableCell>
                      <div className="flex items-center gap-1">
                        {isTeacher && (
                          <>
                            <Button variant="ghost" size="sm" onClick={() => openEditModal(grade)}>
                              <Edit className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm" onClick={() => handleDelete(grade.id)}>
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

      {/* Create/Edit Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => { setShowCreateModal(false); setEditingGrade(null); }}
        title={editingGrade ? 'Редактировать оценку' : 'Выставить оценку'}
        size="lg"
      >
        <GradeForm
          onSubmit={handleSubmit}
          defaultValues={editingGrade ? {
            student_id: editingGrade.student_id,
            subject_id: editingGrade.subject_id,
            grade_value: editingGrade.grade_value,
            grade_type: editingGrade.grade_type,
            topic: editingGrade.topic,
            comment: editingGrade.comment,
            grade_date: editingGrade.grade_date?.split('T')[0],
            weight: editingGrade.weight,
          } : {
            grade_value: 5,
            grade_type: 'classwork',
            grade_date: new Date().toISOString().split('T')[0],
            weight: 1,
          }}
          isLoading={createMutation.isPending || updateMutation.isPending}
        />
      </Modal>
    </div>
  )
}

// Student Diary View
function StudentDiary({ grades }: { grades: any[] }) {
  // Group by subject
  const subjectsMap = grades.reduce((acc, grade) => {
    const subjectName = grade.subject?.name || 'Неизвестно'
    if (!acc[subjectName]) acc[subjectName] = []
    acc[subjectName].push(grade)
    return acc
  }, {} as Record<string, any[]>)

  const subjects = Object.entries(subjectsMap).map(([name, grades]) => {
    const avg = grades.reduce((sum, g) => sum + g.grade_value, 0) / grades.length
    return { name, grades, avg: avg.toFixed(2) }
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-secondary-900">Мой дневник</h1>
        <p className="text-secondary-500">Все ваши оценки по предметам</p>
      </div>

      {subjects.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center text-secondary-500">
            Оценок пока нет
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {subjects.map(({ name, grades, avg }) => (
            <Card key={name}>
              <CardHeader className="flex flex-row items-center justify-between">
                <CardTitle>{name}</CardTitle>
                <Badge variant="primary">Средний: {avg}</Badge>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {grades
                    .sort((a: any, b: any) => new Date(b.grade_date).getTime() - new Date(a.grade_date).getTime())
                    .map((grade: any) => (
                      <span
                        key={grade.id}
                        className={cn(
                          'px-3 py-1 rounded-lg text-sm font-medium',
                          getGradeColor(grade.grade_value)
                        )}
                        title={`${getGradeLabel(grade.grade_value)} • ${formatDate(grade.grade_date)} • ${grade.grade_type}`}
                      >
                        {grade.grade_value}
                      </span>
                    ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

// Grade Form Component
function GradeForm({ onSubmit, defaultValues, isLoading }: { onSubmit: (data: GradeForm) => void; defaultValues: Partial<GradeForm>; isLoading: boolean }) {
  const { register, handleSubmit, formState: { errors }, watch, setValue } = useForm<GradeForm>({
    resolver: zodResolver(gradeSchema),
    defaultValues,
  })

  // Mock data for selects - replace with actual API calls
  const students = [
    { id: '1', full_name: 'Иванов Иван Иванович', class: '10А' },
    { id: '2', full_name: 'Петров Петр Петрович', class: '10А' },
    { id: '3', full_name: 'Сидорова Мария Сергеевна', class: '10Б' },
  ]

  const subjects = [
    { id: '1', name: 'Математика' },
    { id: '2', name: 'Русский язык' },
    { id: '3', name: 'Физика' },
    { id: '4', name: 'Химия' },
  ]

  const gradeTypes = [
    { value: 'homework', label: 'Домашняя работа' },
    { value: 'classwork', label: 'Классная работа' },
    { value: 'test', label: 'Контрольная работа' },
    { value: 'quiz', label: 'Самостоятельная работа' },
    { value: 'exam', label: 'Экзамен' },
    { value: 'oral', label: 'Устный ответ' },
  ]

  return (
    <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Select
          label="Ученик *"
          error={errors.student_id?.message}
          value={watch('student_id')}
          onChange={(e) => setValue('student_id', e.target.value)}
          options={students.map(s => ({ value: s.id, label: `${s.full_name} (${s.class})` }))}
          placeholder="Выберите ученика"
        />
        <Select
          label="Предмет *"
          error={errors.subject_id?.message}
          value={watch('subject_id')}
          onChange={(e) => setValue('subject_id', e.target.value)}
          options={subjects.map(s => ({ value: s.id, label: s.name }))}
          placeholder="Выберите предмет"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Оценка *"
          type="number"
          min={1}
          max={5}
          error={errors.grade_value?.message}
          {...register('grade_value', { valueAsNumber: true })}
        />
        <Select
          label="Тип оценки *"
          error={errors.grade_type?.message}
          value={watch('grade_type')}
          onChange={(e) => setValue('grade_type', e.target.value)}
          options={gradeTypes}
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input
          label="Дата *"
          type="date"
          error={errors.grade_date?.message}
          {...register('grade_date')}
        />
        <Input
          label="Вес"
          type="number"
          min={0.1}
          max={10}
          step={0.1}
          error={errors.weight?.message}
          {...register('weight', { valueAsNumber: true })}
        />
      </div>

      <Input label="Тема" placeholder="Например: Квадратные уравнения" {...register('topic')} />
      <div className="relative">
        <label className="block text-sm font-medium text-secondary-700 mb-1">Комментарий</label>
        <textarea
          className="w-full rounded-lg border border-secondary-300 bg-white px-3 py-2 text-sm placeholder:text-secondary-400 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20 resize-y min-h-[80px]"
          {...register('comment')}
        />
      </div>

      <div className="flex justify-end gap-3 pt-4 border-t border-secondary-200">
        <Button type="button" variant="secondary" onClick={() => {}}>Отмена</Button>
        <Button type="submit" loading={isLoading}>
          {defaultValues.student_id ? 'Сохранить' : 'Создать'}
        </Button>
      </div>
    </form>
  )
}