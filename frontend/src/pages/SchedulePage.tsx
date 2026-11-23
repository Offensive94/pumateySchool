/**
 * Schedule page.
 */

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { scheduleApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Select } from '@/components/ui/Input'
import { formatDate } from '@/utils'
import { Calendar, Plus, Download, Upload, Filter, ChevronLeft, ChevronRight } from 'lucide-react'
import { cn } from '@/utils'

const DAYS = [
  { num: 1, name: 'Понедельник', short: 'Пн' },
  { num: 2, name: 'Вторник', short: 'Вт' },
  { num: 3, name: 'Среда', short: 'Ср' },
  { num: 4, name: 'Четверг', short: 'Чт' },
  { num: 5, name: 'Пятница', short: 'Пт' },
  { num: 6, name: 'Суббота', short: 'Сб' },
  { num: 7, name: 'Воскресенье', short: 'Вс' },
]

const LESSON_TIMES = [
  { num: 1, start: '08:00', end: '08:45' },
  { num: 2, start: '08:55', end: '09:40' },
  { num: 3, start: '09:50', end: '10:35' },
  { num: 4, start: '10:45', end: '11:30' },
  { num: 5, start: '11:40', end: '12:25' },
  { num: 6, start: '12:35', end: '13:20' },
  { num: 7, start: '13:30', end: '14:15' },
  { num: 8, start: '14:25', end: '15:10' },
]

function ScheduleTable({ scheduleGrid, isStudent, currentWeekOffset, onWeekChange }: {
  scheduleGrid: any[]
  isStudent: boolean
  currentWeekOffset: number
  onWeekChange: (offset: number) => void
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="bg-secondary-50 border-b border-secondary-200">
            <th className="w-24 px-3 py-2 text-center font-medium text-secondary-500 uppercase tracking-wider">
              Время
            </th>
            {DAYS.map(day => (
              <th key={day.num} className="px-3 py-2 text-center font-medium text-secondary-500 uppercase tracking-wider border-l border-secondary-100">
                <div className="font-semibold">{day.short}</div>
                <div className="text-xs text-secondary-400">{day.name}</div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {scheduleGrid.map((row: any, rowIndex: number) => (
            <tr key={row.day.num} className={rowIndex % 2 === 0 ? 'bg-white' : 'bg-secondary-50/50'}>
              <td className="px-3 py-2 text-center text-secondary-600 font-medium border-r border-secondary-100 whitespace-nowrap">
                {LESSON_TIMES[rowIndex]?.start} - {LESSON_TIMES[rowIndex]?.end}
              </td>
              {row.lessons.map((lesson: any, dayIndex: number) => (
                <td key={dayIndex} className="px-2 py-2 border-l border-secondary-100 min-h-[80px] max-w-[200px]">
                  {lesson ? (
                    <div className="p-2 bg-white rounded-lg border border-secondary-200 hover:shadow-md transition-shadow h-full">
                      <p className="font-medium text-secondary-900 truncate">{lesson.subject?.name}</p>
                      <p className="text-xs text-secondary-500">{lesson.teacher?.full_name || 'Учитель не назначен'}</p>
                      <p className="text-xs text-secondary-400">{lesson.room_number || 'Кабинет не указан'}</p>
                      {!isStudent && lesson.changes?.length > 0 && (
                        <Badge variant="warning" size="xs" className="mt-1">Замена</Badge>
                      )}
                    </div>
                  ) : (
                    <div className="h-full flex items-center justify-center">
                      <span className="text-secondary-300 text-xs">—</span>
                    </div>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function getWeekRange(offset: number): string {
  const now = new Date()
  const monday = new Date(now)
  monday.setDate(now.getDate() - now.getDay() + 1 + offset * 7)
  const sunday = new Date(monday)
  sunday.setDate(monday.getDate() + 6)
  return `${formatDate(monday.toISOString(), 'dd.MM')} - ${formatDate(sunday.toISOString(), 'dd.MM')}`
}

export default function SchedulePage() {
  const { user } = useAuthStore()
  const isAdmin = ['director', 'deputy_director', 'head_teacher'].includes(user?.role || '')
  const isTeacher = user?.role === 'teacher' || isAdmin
  const isStudent = user?.role === 'student'

  const [selectedClass, setSelectedClass] = useState<string>('')
  const [weekOffset, setWeekOffset] = useState(0)

  // Fetch data
  const { data: scheduleData, isLoading } = useQuery({
    queryKey: ['schedule', selectedClass, user?.id, user?.role],
    queryFn: () => scheduleApi.list({
      class_id: selectedClass || undefined,
    }),
    enabled: !!user,
  })

  const { data: classes } = useQuery({
    queryKey: ['classes'],
    queryFn: () => scheduleApi.list({}),
  })

  const schedule = scheduleData || []

  // Group by day and lesson
  const scheduleGrid = DAYS.map(day => ({
    day,
    lessons: Array.from({ length: 8 }, (_, i) => i + 1).map(lessonNum => {
      const entry = schedule.find((s: any) => s.weekday === day.num && s.lesson_number === lessonNum)
      return entry
    })
  }))

  // Student view - read only
  if (isStudent) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Моё расписание</h1>
          <p className="text-secondary-500">Расписание уроков на неделю</p>
        </div>
        <ScheduleTable
          scheduleGrid={scheduleGrid}
          isStudent={true}
          currentWeekOffset={weekOffset}
          onWeekChange={setWeekOffset}
        />
      </div>
    )
  }

  // Teacher/Admin view
  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-secondary-900">Расписание</h1>
          <p className="text-secondary-500">Управление расписанием уроков</p>
        </div>
        <div className="flex items-center gap-2">
          {isAdmin && (
            <Select
              value={selectedClass}
              onChange={(e) => setSelectedClass(e.target.value)}
              options={[
                { value: '', label: 'Все классы' },
                ...(classes || []).map((c: any) => ({ value: c.id, label: c.name })),
              ]}
              className="w-48"
            />
          )}
          {isAdmin && (
            <>
              <Button variant="outline" onClick={() => {}}>Шаблоны</Button>
              <Button variant="outline" onClick={() => {}}>
                <Upload className="h-4 w-4 mr-2" /> Импорт Excel
              </Button>
              <Button onClick={() => {}}>
                <Plus className="h-4 w-4 mr-2" /> Добавить урок
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Week navigation */}
      <Card className="mb-4">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <Button variant="ghost" size="sm" onClick={() => setWeekOffset(w => w - 1)}>
              <ChevronLeft className="h-4 w-4" />
            </Button>
            <h3 className="text-lg font-medium text-secondary-900 text-center">
              Неделя {getWeekRange(weekOffset)}
            </h3>
            <Button variant="ghost" size="sm" onClick={() => setWeekOffset(w => w + 1)}>
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Schedule table */}
      <Card>
        <CardContent className="p-0">
          {isLoading ? (
            <div className="p-8 text-center">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600 mx-auto" />
              <p className="mt-2 text-secondary-500">Загрузка...</p>
            </div>
          ) : (
            <ScheduleTable
              scheduleGrid={scheduleGrid}
              isStudent={false}
              currentWeekOffset={weekOffset}
              onWeekChange={setWeekOffset}
            />
          )}
        </CardContent>
      </Card>
    </div>
  )
}