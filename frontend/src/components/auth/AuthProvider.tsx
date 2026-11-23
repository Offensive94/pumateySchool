/**
 * Authentication provider - initializes auth state from storage.
 */

import { useEffect } from 'react'
import { useAuthStore } from '@/store/auth'
import { authApi } from '@/services/api'

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const { setAuth, setUser, setLoading, clearAuth, isAuthenticated, accessToken } = useAuthStore()

  useEffect(() => {
    const initAuth = async () => {
      // Check if we have tokens in storage
      const storedAccess = localStorage.getItem('accessToken')
      const storedRefresh = localStorage.getItem('refreshToken')
      const storedUser = localStorage.getItem('user')

      if (storedAccess && storedRefresh && storedUser) {
        try {
          // Verify token by fetching user profile
          const user = await authApi.getMe()
          setAuth(storedAccess, storedRefresh, user)
        } catch {
          // Token invalid, clear auth
          clearAuth()
        }
      }
      setLoading(false)
    }

    initAuth()
  }, [setAuth, setLoading, clearAuth])

  // Listen for auth changes from other tabs
  useEffect(() => {
    const handleStorageChange = (e: StorageEvent) => {
      if (e.key === 'auth-storage' && e.newValue) {
        try {
          const state = JSON.parse(e.newValue)
          if (state.state?.isAuthenticated && state.state?.accessToken) {
            // Reload to sync state
            window.location.reload()
          } else if (!state.state?.isAuthenticated) {
            clearAuth()
          }
        } catch {
          // Ignore parse errors
        }
      }
    }

    window.addEventListener('storage', handleStorageChange)
    return () => window.removeEventListener('storage', handleStorageChange)
  }, [clearAuth])

  return <>{children}</>
}