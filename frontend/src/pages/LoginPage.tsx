/**
 * Login page.
 */

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { authApi } from '@/services/api'
import { useAuthStore } from '@/store/auth'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { AuthLayout } from '@/components/layout/MainLayout'
import { cn } from '@/utils'
import { Eye, EyeOff, Loader2 } from 'lucide-react'

const loginSchema = z.object({
  username: z.string().min(1, 'Введите email или имя пользователя'),
  password: z.string().min(1, 'Введите пароль'),
  remember_me: z.boolean().optional(),
})

type LoginForm = z.infer<typeof loginSchema>

export default function LoginPage() {
  const navigate = useNavigate()
  const { setAuth } = useAuthStore()
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { remember_me: false },
  })

  const onSubmit = async (data: LoginForm) => {
    setIsLoading(true)
    try {
      const response = await authApi.login(data)
      setAuth(response.access_token, response.refresh_token, response.user)
      toast.success('Успешный вход!')
      navigate('/dashboard')
    } catch (error: any) {
      const message = error.response?.data?.detail || 'Неверный email или пароль'
      toast.error(message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <AuthLayout>
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
        <div className="text-center mb-8">
          <h2 className="text-2xl font-bold text-secondary-900">Вход в систему</h2>
          <p className="text-secondary-500 mt-1">Введите свои учетные данные</p>
        </div>

        <div className="space-y-4">
          <Input
            label="Email или имя пользователя"
            type="text"
            placeholder="ivanov@school.ru"
            autoComplete="username"
            error={errors.username?.message}
            {...register('username')}
          />

          <div className="relative">
            <Input
              label="Пароль"
              type={showPassword ? 'text' : 'password'}
              placeholder="••••••••"
              autoComplete="current-password"
              error={errors.password?.message}
              {...register('password')}
            />
            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              className="absolute right-3 top-[38px] text-secondary-400 hover:text-secondary-600"
              aria-label={showPassword ? 'Скрыть пароль' : 'Показать пароль'}
            >
              {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
            </button>
          </div>

          <div className="flex items-center justify-between">
            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                className="h-4 w-4 rounded border-secondary-300 text-primary-600 focus:ring-primary-500"
                {...register('remember_me')}
              />
              <span className="text-sm text-secondary-600">Запомнить меня</span>
            </label>
            <a href="/forgot-password" className="text-sm text-primary-600 hover:text-primary-700">
              Забыли пароль?
            </a>
          </div>

          <Button type="submit" className="w-full" size="lg" loading={isLoading}>
            {isLoading && <Loader2 className="h-4 w-4 animate-spin" />}
            Войти
          </Button>
        </div>

        <div className="text-center text-sm text-secondary-500">
          <p>Демо-доступ:</p>
          <p className="font-mono text-secondary-700">admin@pumateyschool.com / admin123</p>
        </div>
      </form>
    </AuthLayout>
  )
}