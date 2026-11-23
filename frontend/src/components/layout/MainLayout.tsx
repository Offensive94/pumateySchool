/**
 * Main layout component.
 */

import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { TopBar } from './TopBar'
import { useUIStore } from '@/store/ui'
import { cn } from '@/utils'

export const MainLayout = () => {
  const { sidebarOpen, sidebarCollapsed } = useUIStore()

  return (
    <div className="min-h-screen bg-secondary-50">
      <Sidebar />
      <div className={cn('lg:ml-64 min-h-screen transition-all duration-300', sidebarCollapsed && 'lg:ml-20')}>
        <TopBar />
        <main className="pt-4 pb-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}

/**
 * Auth layout for login/register pages
 */
export const AuthLayout = ({ children }: { children: React.ReactNode }) => (
  <div className="min-h-screen bg-secondary-50 flex items-center justify-center p-4">
    <div className="w-full max-w-md">
      <div className="text-center mb-8">
        <div className="inline-flex items-center justify-center h-16 w-16 rounded-2xl bg-primary-600 mb-4">
          <svg className="h-10 w-10 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
          </svg>
        </div>
        <h1 className="text-2xl font-bold text-secondary-900">Pumatey School</h1>
        <p className="text-secondary-500 mt-1">Система управления школой</p>
      </div>
      <div className="bg-white rounded-2xl border border-secondary-200 shadow-sm p-8">
        {children}
      </div>
    </div>
  </div>
)