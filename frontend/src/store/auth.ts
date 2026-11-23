/**
 * Authentication store using Zustand.
 */

import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User, Role } from '@/types/api'

interface AuthState {
  user: User | null
  accessToken: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  isLoading: boolean

  // Actions
  setAuth: (accessToken: string, refreshToken: string, user: User) => void
  setUser: (user: User) => void
  clearAuth: () => void
  setLoading: (loading: boolean) => void
  hasRole: (roles: Role[]) => boolean
  isAdmin: () => boolean
  isTeacher: () => boolean
  isStudent: () => boolean
  isParent: () => boolean
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: true,

      setAuth: (accessToken, refreshToken, user) =>
        set({
          accessToken,
          refreshToken,
          user,
          isAuthenticated: true,
          isLoading: false,
        }),

      setUser: (user) =>
        set({ user }),

      clearAuth: () =>
        set({
          user: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
          isLoading: false,
        }),

      setLoading: (isLoading) =>
        set({ isLoading }),

      hasRole: (roles) => {
        const user = get().user
        return user ? roles.includes(user.role) : false
      },

      isAdmin: () => {
        const user = get().user
        return user ? ['director', 'deputy_director', 'head_teacher'].includes(user.role) : false
      },

      isTeacher: () => {
        const user = get().user
        return user ? ['teacher', 'director', 'deputy_director', 'head_teacher'].includes(user.role) : false
      },

      isStudent: () => {
        const user = get().user
        return user?.role === 'student'
      },

      isParent: () => {
        const user = get().user
        return user?.role === 'parent'
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

// Selectors for performance
export const useUser = () => useAuthStore((state) => state.user)
export const useAccessToken = () => useAuthStore((state) => state.accessToken)
export const useIsAuthenticated = () => useAuthStore((state) => state.isAuthenticated)
export const useIsLoading = () => useAuthStore((state) => state.isLoading)
export const useHasRole = (roles: Role[]) => useAuthStore((state) => state.hasRole(roles))
export const useIsAdmin = () => useAuthStore((state) => state.isAdmin())
export const useIsTeacher = () => useAuthStore((state) => state.isTeacher())
export const useIsStudent = () => useAuthStore((state) => state.isStudent())
export const useIsParent = () => useAuthStore((state) => state.isParent())

// Non-hook helpers for use outside React components (e.g., axios interceptors)
export const getAuth = () => useAuthStore.getState()
export const setAuth = (accessToken: string, refreshToken: string, user: User) => useAuthStore.getState().setAuth(accessToken, refreshToken, user)
export const clearAuth = () => useAuthStore.getState().clearAuth()