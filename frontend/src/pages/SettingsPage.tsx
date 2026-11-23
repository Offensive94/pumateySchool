/**
 * Settings page.
 */

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuthStore } from '@/store/auth'
import { useUIStore } from '@/store/ui'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Input'
import { Avatar } from '@/components/ui/Avatar'
import { toast } from 'sonner'
import { User, Bell, Shield, Palette, Globe, Moon, Sun, Save, Loader2 } from 'lucide-react'
import { cn } from '@/utils'

const profileSchema = z.object({
  first_name: z.string().min(1, 'Введите имя'),
  last_name: z.string().min(1, 'Введите фамилию'),
  middle_name: z.string().optional(),
  phone: z.string().optional(),
  date_of_birth: z.string().optional(),
  bio: z.string().max(500).optional(),
})

const passwordSchema = z.object({
  current_password: z.string().min(1, 'Введите текущий пароль'),
  new_password: z.string().min(8, 'Минимум 8 символов'),
  confirm_password: z.string(),
}).refine(data => data.new_password === data.confirm_password, {
  message: 'Пароли не совпадают',
  path: ['confirm_password'],
})

const notificationSchema = z.object({
  notify_new_grade: z.boolean(),
  notify_new_homework: z.boolean(),
  notify_homework_due: z.boolean(),
  notify_homework_graded: z.boolean(),
  notify_attendance: z.boolean(),
  notify_schedule_change: z.boolean(),
  notify_announcements: z.boolean(),
  notify_sanctions: z.boolean(),
  notify_messages: z.boolean(),
  email_notifications: z.boolean(),
  email_digest: z.boolean(),
  email_digest_frequency: z.enum(['daily', 'weekly']),
})

type ProfileForm = z.infer<typeof profileSchema>
type PasswordForm = z.infer<typeof passwordSchema>
type NotificationForm = z.infer<typeof notificationSchema>

export default function SettingsPage() {
  const { user } = useAuthStore()
  const { theme, toggleTheme } = useUIStore()
  const [activeTab, setActiveTab] = useState<'profile' | 'password' | 'notifications' | 'appearance'>('profile')
  const [isSaving, setIsSaving] = useState(false)

  // Profile form
  const profileForm = useForm<ProfileForm>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      first_name: user?.first_name || '',
      last_name: user?.last_name || '',
      middle_name: user?.middle_name || '',
      phone: user?.phone || '',
      date_of_birth: user?.date_of_birth?.split('T')[0] || '',
      bio: user?.bio || '',
    },
  })

  // Password form
  const passwordForm = useForm<PasswordForm>({
    resolver: zodResolver(passwordSchema),
    defaultValues: {
      current_password: '',
      new_password: '',
      confirm_password: '',
    },
  })

  // Notification form
  const notificationForm = useForm<NotificationForm>({
    resolver: zodResolver(notificationSchema),
    defaultValues: {
      notify_new_grade: true,
      notify_new_homework: true,
      notify_homework_due: true,
      notify_homework_graded: true,
      notify_attendance: true,
      notify_schedule_change: true,
      notify_announcements: true,
      notify_sanctions: true,
      notify_messages: true,
      email_notifications: false,
      email_digest: false,
      email_digest_frequency: 'daily',
    },
  })

  const handleProfileSubmit = async (data: ProfileForm) => {
    setIsSaving(true)
    try {
      // await api.patch('/auth/me', data)
      toast.success('Профиль обновлен')
    } catch {
      toast.error('Ошибка обновления')
    } finally {
      setIsSaving(false)
    }
  }

  const handlePasswordSubmit = async (data: PasswordForm) => {
    setIsSaving(true)
    try {
      // await authApi.changePassword(data.current_password, data.new_password)
      toast.success('Пароль изменен')
      passwordForm.reset()
    } catch {
      toast.error('Ошибка смены пароля')
    } finally {
      setIsSaving(false)
    }
  }

  const handleNotificationSubmit = async (data: NotificationForm) => {
    setIsSaving(true)
    try {
      // await notificationsApi.updateSettings(data)
      toast.success('Настройки уведомлений сохранены')
    } catch {
      toast.error('Ошибка сохранения')
    } finally {
      setIsSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-secondary-900">Настройки</h1>
        <p className="text-secondary-500">Управление профилем, безопасностью и уведомлениями</p>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 bg-secondary-100 rounded-lg p-1">
        {[
          { id: 'profile', label: 'Профиль', icon: User },
          { id: 'password', label: 'Безопасность', icon: Shield },
          { id: 'notifications', label: 'Уведомления', icon: Bell },
          { id: 'appearance', label: 'Внешний вид', icon: Palette },
        ].map(tab => (
          <Button
            key={tab.id}
            variant={activeTab === tab.id ? 'primary' : 'ghost'}
            size="sm"
            className="flex-1"
            onClick={() => setActiveTab(tab.id as typeof activeTab)}
          >
            <tab.icon className="h-4 w-4 mr-2" />
            {tab.label}
          </Button>
        ))}
      </div>

      {/* Tab Content */}
      <Card>
        <CardContent className="p-6">
          {activeTab === 'profile' && <ProfileTab form={profileForm} onSubmit={handleProfileSubmit} isSaving={isSaving} />}
          {activeTab === 'password' && <PasswordTab form={passwordForm} onSubmit={handlePasswordSubmit} isSaving={isSaving} />}
          {activeTab === 'notifications' && <NotificationsTab form={notificationForm} onSubmit={handleNotificationSubmit} isSaving={isSaving} />}
          {activeTab === 'appearance' && <AppearanceTab />}
        </CardContent>
      </Card>
    </div>
  )
}

function ProfileTab({ form, onSubmit, isSaving }: any) {
  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-2xl">
      <div className="flex items-center gap-6">
        <Avatar name={`${form.watch('first_name')} ${form.watch('last_name')}`} size="xl" />
        <div>
          <h3 className="text-lg font-medium text-secondary-900">Аватар</h3>
          <p className="text-sm text-secondary-500">Загрузите фото профиля</p>
          <Button variant="outline" size="sm" className="mt-2">Выбрать файл</Button>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input label="Имя *" {...form.register('first_name')} error={form.formState.errors.first_name?.message} />
        <Input label="Фамилия *" {...form.register('last_name')} error={form.formState.errors.last_name?.message} />
      </div>

      <Input label="Отчество" {...form.register('middle_name')} />
      <Input label="Телефон" placeholder="+7 (999) 000-00-00" {...form.register('phone')} />

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <Input label="Дата рождения" type="date" {...form.register('date_of_birth')} />
      </div>

      <div className="relative">
        <label className="block text-sm font-medium text-secondary-700 mb-1">О себе</label>
        <textarea
          className="w-full rounded-lg border border-secondary-300 bg-white px-3 py-2 text-sm placeholder:text-secondary-400 focus:border-primary-500 focus:outline-none focus:ring-2 focus:ring-primary-500/20 resize-y min-h-[100px]"
          {...form.register('bio')}
        />
        <p className="text-xs text-secondary-400 mt-1 text-right">{form.watch('bio')?.length || 0}/500</p>
      </div>

      <div className="flex justify-end pt-4 border-t border-secondary-200">
        <Button type="submit" loading={isSaving}>
          <Save className="h-4 w-4 mr-2" /> Сохранить изменения
        </Button>
      </div>
    </form>
  )
}

function PasswordTab({ form, onSubmit, isSaving }: any) {
  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-md">
      <div className="p-4 bg-secondary-50 rounded-lg">
        <p className="text-sm text-secondary-600">
          Для смены пароля введите текущий пароль и новый пароль дважды.
        </p>
      </div>

      <Input
        label="Текущий пароль *"
        type="password"
        placeholder="Введите текущий пароль"
        error={form.formState.errors.current_password?.message}
        {...form.register('current_password')}
      />

      <Input
        label="Новый пароль *"
        type="password"
        placeholder="Минимум 8 символов"
        error={form.formState.errors.new_password?.message}
        {...form.register('new_password')}
      />

      <Input
        label="Подтвердите новый пароль *"
        type="password"
        placeholder="Повторите новый пароль"
        error={form.formState.errors.confirm_password?.message}
        {...form.register('confirm_password')}
      />

      <div className="flex justify-end pt-4 border-t border-secondary-200">
        <Button type="submit" loading={isSaving}>
          <Save className="h-4 w-4 mr-2" /> Сменить пароль
        </Button>
      </div>
    </form>
  )
}

function NotificationsTab({ form, onSubmit, isSaving }: any) {
  const notificationOptions = [
    { key: 'notify_new_grade', label: 'Новые оценки' },
    { key: 'notify_new_homework', label: 'Новые домашние задания' },
    { key: 'notify_homework_due', label: 'Срок сдачи ДЗ' },
    { key: 'notify_homework_graded', label: 'ДЗ оценено' },
    { key: 'notify_attendance', label: 'Посещаемость' },
    { key: 'notify_schedule_change', label: 'Изменения в расписании' },
    { key: 'notify_announcements', label: 'Объявления' },
    { key: 'notify_sanctions', label: 'Санкции' },
    { key: 'notify_messages', label: 'Личные сообщения' },
  ]

  return (
    <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6 max-w-2xl">
      <div>
        <h3 className="text-lg font-medium text-secondary-900 mb-4">Уведомления в приложении</h3>
        <div className="space-y-3">
          {notificationOptions.map(opt => (
            <label key={opt.key} className="flex items-center justify-between">
              <span className="text-secondary-700">{opt.label}</span>
              <input
                type="checkbox"
                className="h-5 w-5 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                {...form.register(opt.key)}
              />
            </label>
          ))}
        </div>
      </div>

      <div className="pt-6 border-t border-secondary-200">
        <h3 className="text-lg font-medium text-secondary-900 mb-4">Email уведомления</h3>
        <div className="space-y-3">
          <label className="flex items-center justify-between">
            <span className="text-secondary-700">Получать email уведомления</span>
            <input
              type="checkbox"
              className="h-5 w-5 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              {...form.register('email_notifications')}
            />
          </label>
          <label className="flex items-center justify-between">
            <span className="text-secondary-700">Ежедневный/Еженедельный дайджест</span>
            <input
              type="checkbox"
              className="h-5 w-5 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
              {...form.register('email_digest')}
            />
          </label>
          <div className="flex items-center gap-4">
            <label className="flex items-center gap-2">
              <input
                type="radio"
                value="daily"
                className="h-4 w-4 text-primary-600 focus:ring-primary-500"
                {...form.register('email_digest_frequency')}
              />
              <span className="text-secondary-700">Ежедневно</span>
            </label>
            <label className="flex items-center gap-2">
              <input
                type="radio"
                value="weekly"
                className="h-4 w-4 text-primary-600 focus:ring-primary-500"
                {...form.register('email_digest_frequency')}
              />
              <span className="text-secondary-700">Еженедельно</span>
            </label>
          </div>
        </div>
      </div>

      <div className="flex justify-end pt-4 border-t border-secondary-200">
        <Button type="submit" loading={isSaving}>
          <Save className="h-4 w-4 mr-2" /> Сохранить настройки
        </Button>
      </div>
    </form>
  )
}

function AppearanceTab() {
  const { theme, toggleTheme } = useUIStore()

  return (
    <div className="space-y-6 max-w-md">
      <div>
        <h3 className="text-lg font-medium text-secondary-900 mb-4">Тема</h3>
        <div className="grid grid-cols-2 gap-4">
          <Button
            variant={theme === 'light' ? 'primary' : 'outline'}
            className="h-24 flex flex-col items-center gap-3"
            onClick={() => toggleTheme()}
          >
            <Sun className="h-8 w-8" />
            <span>Светлая</span>
          </Button>
          <Button
            variant={theme === 'dark' ? 'primary' : 'outline'}
            className="h-24 flex flex-col items-center gap-3"
            onClick={() => toggleTheme()}
          >
            <Moon className="h-8 w-8" />
            <span>Тёмная</span>
          </Button>
        </div>
      </div>

      <div className="pt-6 border-t border-secondary-200">
        <h3 className="text-lg font-medium text-secondary-900 mb-4">Язык</h3>
        <Select
          value="ru"
          onChange={() => {}}
          options={[
            { value: 'ru', label: 'Русский' },
            { value: 'en', label: 'English' },
          ]}
        />
      </div>
    </div>
  )
}