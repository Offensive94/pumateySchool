/**
 * API Client using Axios with TanStack Query integration.
 */

import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios'
import { getAuth, setAuth, clearAuth } from '@/store/auth'

const API_BASE_URL = import.meta.env.VITE_API_URL || '/api/v1'

class ApiClient {
  private client: AxiosInstance

  constructor() {
    this.client = axios.create({
      baseURL: API_BASE_URL,
      headers: {
        'Content-Type': 'application/json',
      },
      timeout: 30000,
    })

    this.setupInterceptors()
  }

  private setupInterceptors() {
    // Request interceptor - add auth token
    this.client.interceptors.request.use(
      (config: InternalAxiosRequestConfig) => {
        const { accessToken } = getAuth()
        if (accessToken && config.headers) {
          config.headers.Authorization = `Bearer ${accessToken}`
        }
        return config
      },
      (error) => Promise.reject(error)
    )

    // Response interceptor - handle token refresh
    this.client.interceptors.response.use(
      (response) => response,
      async (error: AxiosError) => {
        const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean }

        if (error.response?.status === 401 && !originalRequest._retry) {
          originalRequest._retry = true

          try {
            const { refreshToken } = getAuth()
            if (refreshToken) {
              const response = await axios.post(`${API_BASE_URL}/auth/refresh`, {
                refresh_token: refreshToken,
              })

              const { access_token, refresh_token } = response.data
              setAuth(access_token, refresh_token)

              if (originalRequest.headers) {
                originalRequest.headers.Authorization = `Bearer ${access_token}`
              }

              return this.client(originalRequest)
            }
          } catch {
            clearAuth()
            window.location.href = '/login'
          }
        }

        return Promise.reject(error)
      }
    )
  }

  // Generic request methods
  async get<T>(url: string, params?: Record<string, unknown>) {
    const response = await this.client.get<T>(url, { params })
    return response.data
  }

  async post<T>(url: string, data?: unknown) {
    const response = await this.client.post<T>(url, data)
    return response.data
  }

  async patch<T>(url: string, data?: unknown) {
    const response = await this.client.patch<T>(url, data)
    return response.data
  }

  async put<T>(url: string, data?: unknown) {
    const response = await this.client.put<T>(url, data)
    return response.data
  }

  async delete<T>(url: string) {
    const response = await this.client.delete<T>(url)
    return response.data
  }

  // File upload
  async upload<T>(url: string, file: File, onProgress?: (progress: number) => void) {
    const formData = new FormData()
    formData.append('file', file)

    const response = await this.client.post<T>(url, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (progressEvent) => {
        if (onProgress && progressEvent.total) {
          onProgress(Math.round((progressEvent.loaded * 100) / progressEvent.total))
        }
      },
    })
    return response.data
  }
}

export const api = new ApiClient()

// API endpoint functions
export const authApi = {
  login: (data: { username: string; password: string; remember_me?: boolean }) =>
    api.post<{ access_token: string; refresh_token: string; user: any }>('/auth/login', data),

  refresh: (refresh_token: string) =>
    api.post<{ access_token: string; refresh_token: string; user: any }>('/auth/refresh', { refresh_token }),

  logout: (access_token: string, refresh_token: string) =>
    api.post('/auth/logout', {}, {
      headers: { Authorization: `Bearer ${access_token}` },
    }),

  requestPasswordReset: (email: string) =>
    api.post('/auth/password/reset', { email }),

  confirmPasswordReset: (token: string, new_password: string) =>
    api.post('/auth/password/reset/confirm', { token, new_password }),

  changePassword: (current_password: string, new_password: string) =>
    api.post('/auth/password/change', { current_password, new_password }),

  getMe: () => api.get<any>('/auth/me'),

  updateMe: (data: Partial<any>) => api.patch<any>('/auth/me', data),
}

export const usersApi = {
  list: (params?: { page?: number; page_size?: number; role?: string; search?: string; is_active?: boolean }) =>
    api.get<{ users: any[]; total: number; page: number; page_size: number; total_pages: number }>('/users', params),

  get: (id: string) => api.get<any>(`/users/${id}`),

  create: (data: any) => api.post<any>('/users', data),

  update: (id: string, data: any) => api.patch<any>(`/users/${id}`, data),

  delete: (id: string) => api.delete(`/users/${id}`),

  resetPassword: (id: string, new_password: string) =>
    api.post(`/users/${id}/reset-password`, { new_password }),

  // Profiles
  createTeacherProfile: (userId: string, data: any) =>
    api.post<any>(`/users/${userId}/teacher-profile`, data),

  getTeacherProfile: (userId: string) => api.get<any>(`/users/${userId}/teacher-profile`),

  updateTeacherProfile: (userId: string, data: any) =>
    api.patch<any>(`/users/${userId}/teacher-profile`, data),

  createStudentProfile: (userId: string, data: any) =>
    api.post<any>(`/users/${userId}/student-profile`, data),

  getStudentProfile: (userId: string) => api.get<any>(`/users/${userId}/student-profile`),

  updateStudentProfile: (userId: string, data: any) =>
    api.patch<any>(`/users/${userId}/student-profile`, data),

  createParentProfile: (userId: string, data: any) =>
    api.post<any>(`/users/${userId}/parent-profile`, data),

  getParentProfile: (userId: string) => api.get<any>(`/users/${userId}/parent-profile`),

  updateParentProfile: (userId: string, data: any) =>
    api.patch<any>(`/users/${userId}/parent-profile`, data),
}

export const gradesApi = {
  list: (params?: { page?: number; page_size?: number; subject_id?: string; student_id?: string; grade_type?: string; date_from?: string; date_to?: string }) =>
    api.get<any[]>('/grades', params),

  get: (id: string) => api.get<any>(`/grades/${id}`),

  create: (data: any) => api.post<any>('/grades', data),

  update: (id: string, data: any) => api.patch<any>(`/grades/${id}`, data),

  delete: (id: string) => api.delete(`/grades/${id}`),

  getStudentAverage: (studentId: string, subjectId?: string) =>
    api.get<{ average: number | null }>(`/grades/student/${studentId}/average`, { subject_id: subjectId }),

  // Sections
  createSectionFinalGrade: (data: any) => api.post<any>('/grades/sections', data),

  getSectionFinalGrades: (sectionId: string) => api.get<any[]>(`/grades/sections/${sectionId}/final-grades`),
}

export const homeworkApi = {
  list: (params?: { page?: number; page_size?: number; subject_id?: string; class_id?: string; status?: string }) =>
    api.get<any[]>('/homework', params),

  get: (id: string) => api.get<any>(`/homework/${id}`),

  create: (data: any) => api.post<any>('/homework', data),

  update: (id: string, data: any) => api.patch<any>(`/homework/${id}`, data),

  delete: (id: string) => api.delete(`/homework/${id}`),

  // Submissions
  submit: (homeworkId: string, data: any, file?: File) => {
    const formData = new FormData()
    Object.entries(data).forEach(([key, value]) => {
      if (value !== undefined) formData.append(key, value as string)
    })
    if (file) formData.append('file', file)
    return api.post<any>(`/homework/${homeworkId}/submit`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  getSubmissions: (homeworkId: string) => api.get<any[]>(`/homework/${homeworkId}/submissions`),

  gradeSubmission: (submissionId: string, data: { grade_value: number; teacher_comment?: string }) =>
    api.post<any>(`/homework/submissions/${submissionId}/grade`, data),
}

export const scheduleApi = {
  list: (params?: { page?: number; page_size?: number; class_id?: string; teacher_id?: string; weekday?: number; active_only?: boolean }) =>
    api.get<any[]>('/schedule', params),

  getClassSchedule: (classId: string, params?: { date_from?: string; date_to?: string }) =>
    api.get<any[]>(`/schedule/by-class/${classId}`, params),

  create: (data: any) => api.post<any>('/schedule', data),

  update: (id: string, data: any) => api.patch<any>(`/schedule/${id}`, data),

  delete: (id: string) => api.delete(`/schedule/${id}`),

  // Changes
  createChange: (data: any) => api.post<any>('/schedule/changes', data),

  listChanges: (params?: { page?: number; page_size?: number; schedule_id?: string; date_from?: string; date_to?: string }) =>
    api.get<any[]>('/schedule/changes', params),

  deleteChange: (id: string) => api.delete(`/schedule/changes/${id}`),

  // Bells
  listBells: (active_only?: boolean) => api.get<any[]>('/schedule/bells', { active_only }),

  createBell: (data: any) => api.post<any>('/schedule/bells', data),

  updateBell: (id: string, data: any) => api.patch<any>(`/schedule/bells/${id}`, data),

  deleteBell: (id: string) => api.delete(`/schedule/bells/${id}`),

  // Import
  importExcel: (classId: string, file: File, onProgress?: (p: number) => void) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.upload<any>(`/schedule/import?class_id=${classId}`, file, onProgress)
  },

  // Templates
  listTemplates: (grade_number?: number) => api.get<any[]>('/schedule/templates', { grade_number }),

  createTemplate: (data: any) => api.post<any>('/schedule/templates', data),
}

export const sanctionsApi = {
  list: (params?: { page?: number; page_size?: number; student_id?: string; sanction_type?: string; active_only?: boolean }) =>
    api.get<any[]>('/sanctions', params),

  get: (id: string) => api.get<any>(`/sanctions/${id}`),

  create: (data: any) => api.post<any>('/sanctions', data),

  update: (id: string, data: any) => api.patch<any>(`/sanctions/${id}`, data),

  resolve: (id: string, revoke_reason?: string) => api.post<any>(`/sanctions/${id}/resolve`, { revoke_reason }),

  delete: (id: string) => api.delete(`/sanctions/${id}`),

  getStudentHistory: (studentId: string) => api.get<any[]>(`/sanctions/student/${studentId}/history`),

  getStudentStats: (studentId: string) => api.get<any>(`/sanctions/student/${studentId}/stats`),
}

export const notificationsApi = {
  list: (params?: { page?: number; page_size?: number; unread_only?: boolean; notification_type?: string }) =>
    api.get<any[]>('/notifications', params),

  getUnreadCount: () => api.get<{ count: number }>('/notifications/unread-count'),

  markAsRead: (id: string) => api.post(`/notifications/${id}/read`),

  markAllAsRead: () => api.post('/notifications/read-all'),

  delete: (id: string) => api.delete(`/notifications/${id}`),

  getSettings: () => api.get<any>('/notifications/settings'),

  updateSettings: (data: any) => api.patch<any>('/notifications/settings', data),

  // Announcements
  listAnnouncements: (params?: { page?: number; page_size?: number; active_only?: boolean }) =>
    api.get<any[]>('/notifications/announcements', params),

  createAnnouncement: (data: any) => api.post<any>('/notifications/announcements', data),

  getAnnouncement: (id: string) => api.get<any>(`/notifications/announcements/${id}`),

  updateAnnouncement: (id: string, data: any) => api.patch<any>(`/notifications/announcements/${id}`, data),

  deleteAnnouncement: (id: string) => api.delete(`/notifications/announcements/${id}`),

  // Messages
  listMessages: (params?: { page?: number; page_size?: number; status?: string; sent?: boolean }) =>
    api.get<any[]>('/notifications/messages', params),

  sendMessage: (data: any) => api.post<any>('/notifications/messages', data),

  getMessage: (id: string) => api.get<any>(`/notifications/messages/${id}`),

  updateMessage: (id: string, data: any) => api.patch<any>(`/notifications/messages/${id}`, data),
}

export const auditApi = {
  list: (params?: { page?: number; page_size?: number; user_id?: string; action?: string; model_name?: string; date_from?: string; date_to?: string }) =>
    api.get<any[]>('/audit', params),

  getStats: (days?: number) => api.get<any>('/audit/stats', { days }),

  getUserActivity: (userId: string, days?: number, limit?: number) =>
    api.get<any[]>(`/audit/user/${userId}/activity`, { days, limit }),

  getEntityHistory: (modelName: string, objectId: string, limit?: number) =>
    api.get<any[]>(`/audit/entity/${modelName}/${objectId}`, { limit }),
}

export const subjectsApi = {
  list: () => api.get<any[]>('/subjects'),

  get: (id: string) => api.get<any>(`/subjects/${id}`),

  create: (data: any) => api.post<any>('/subjects', data),

  update: (id: string, data: any) => api.patch<any>(`/subjects/${id}`, data),

  delete: (id: string) => api.delete(`/subjects/${id}`),
}

export const classesApi = {
  list: () => api.get<any[]>('/classes'),

  get: (id: string) => api.get<any>(`/classes/${id}`),

  create: (data: any) => api.post<any>('/classes', data),

  update: (id: string, data: any) => api.patch<any>(`/classes/${id}`, data),

  delete: (id: string) => api.delete(`/classes/${id}`),
}