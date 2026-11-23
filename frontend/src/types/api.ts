/**
 * TypeScript types matching the backend API schemas.
 */

export type UUID = string;

export type Role =
  | 'director'
  | 'deputy_director'
  | 'head_teacher'
  | 'accountant'
  | 'teacher'
  | 'student'
  | 'parent';

export type Gender = 'M' | 'F';

export type SanctionType =
  | 'warning'
  | 'reprimand'
  | 'severe_reprimand'
  | 'temporary_ban'
  | 'access_restriction'
  | 'behavior_points'
  | 'suspension'
  | 'other';

export type GradeType =
  | 'homework'
  | 'classwork'
  | 'test'
  | 'quiz'
  | 'exam'
  | 'project'
  | 'oral'
  | 'practical'
  | 'contour_map'
  | 'verification'
  | 'dictation'
  | 'essay'
  | 'presentation'
  | 'lab_work'
  | 'other';

export type AttendanceStatus =
  | 'present'
  | 'absent'
  | 'late'
  | 'excused'
  | 'sick';

export type ScheduleChangeType =
  | 'substitution'
  | 'cancellation'
  | 'room_change'
  | 'time_change'
  | 'other';

export type NotificationType =
  | 'grade'
  | 'homework'
  | 'homework_due'
  | 'homework_graded'
  | 'attendance'
  | 'schedule_change'
  | 'announcement'
  | 'sanction'
  | 'message'
  | 'system';

export type NotificationPriority = 'low' | 'normal' | 'high' | 'urgent';

export type AnnouncementAudience =
  | 'all'
  | 'students'
  | 'teachers'
  | 'parents'
  | 'staff'
  | 'specific_class'
  | 'specific_grade';

export type HomeworkStatus =
  | 'assigned'
  | 'in_progress'
  | 'submitted'
  | 'graded'
  | 'overdue';

export type HomeworkSubmissionStatus =
  | 'not_submitted'
  | 'submitted'
  | 'graded'
  | 'returned';

export type MessageStatus = 'unread' | 'read' | 'archived';

export type AuditAction =
  | 'create'
  | 'update'
  | 'delete'
  | 'login'
  | 'logout'
  | 'view'
  | 'export'
  | 'import'
  | 'bulk_create'
  | 'bulk_update'
  | 'bulk_delete';

// Base types
export interface Timestamped {
  created_at: string;
  updated_at: string;
}

export interface IDSchema {
  id: UUID;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// User types
export interface UserBase {
  email: string;
  username?: string;
  first_name: string;
  last_name: string;
  middle_name?: string;
  date_of_birth?: string;
  gender?: Gender;
  phone?: string;
  address?: string;
  bio?: string;
}

export interface User extends UserBase, IDSchema, Timestamped {
  role: Role;
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  is_verified: boolean;
  avatar_path?: string;
  last_login?: string;
  deleted_at?: string;
  full_name: string;
}

export interface UserCreate extends UserBase {
  password: string;
  role?: Role;
  is_active?: boolean;
  is_verified?: boolean;
}

export interface UserUpdate {
  email?: string;
  username?: string;
  first_name?: string;
  last_name?: string;
  middle_name?: string;
  date_of_birth?: string;
  gender?: Gender;
  phone?: string;
  address?: string;
  bio?: string;
  role?: Role;
  is_active?: boolean;
  is_verified?: boolean;
}

export interface UserListResponse {
  users: User[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// Auth types
export interface LoginRequest {
  username: string;
  password: string;
  remember_me?: boolean;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface RefreshTokenRequest {
  refresh_token: string;
}

// Profile types
export interface TeacherProfile {
  id: UUID;
  user_id: UUID;
  employee_id: string;
  hire_date: string;
  specialization?: string;
  education?: string;
  experience_years: number;
  office_number?: string;
  work_phone?: string;
  created_at: string;
  updated_at: string;
}

export interface StudentProfile {
  id: UUID;
  user_id: UUID;
  student_id: string;
  enrollment_date: string;
  blood_type?: string;
  allergies?: string;
  medical_notes?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  emergency_contact_relation?: string;
  created_at: string;
  updated_at: string;
}

export interface ParentProfile {
  id: UUID;
  user_id: UUID;
  occupation?: string;
  workplace?: string;
  children: User[];
  created_at: string;
  updated_at: string;
}

// School Class types
export interface SchoolClass {
  id: UUID;
  grade_number: number;
  letter: string;
  academic_year: string;
  class_teacher_id?: UUID;
  room_number?: string;
  max_students: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  students_count: number;
  name: string;
}

// Subject types
export interface Subject {
  id: UUID;
  name: string;
  code: string;
  description?: string;
  grade_levels?: string;
  hours_per_week: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  teachers_count: number;
}

// Grade types
export interface Grade {
  id: UUID;
  student_id: UUID;
  subject_id: UUID;
  teacher_id: UUID;
  grade_value: number;
  grade_type: GradeType;
  topic?: string;
  topic_link_id?: UUID;
  comment?: string;
  grade_date: string;
  weight: number;
  created_at: string;
  updated_at: string;
  student: User;
  teacher: User;
  subject: Subject;
  topic_link?: SubjectTopic;
}

export interface GradeCreate {
  student_id: UUID;
  subject_id: UUID;
  grade_value: number;
  grade_type?: GradeType;
  topic?: string;
  topic_link_id?: UUID;
  comment?: string;
  grade_date?: string;
  weight?: number;
}

export interface GradeUpdate {
  grade_value?: number;
  grade_type?: GradeType;
  topic?: string;
  topic_link_id?: UUID;
  comment?: string;
  grade_date?: string;
  weight?: number;
}

// Subject Section/Topic types
export interface SubjectSection {
  id: UUID;
  subject_id: UUID;
  school_class_id: UUID;
  name: string;
  description?: string;
  order: number;
  start_date?: string;
  end_date?: string;
  final_grade_auto: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  subject: Subject;
  school_class: SchoolClass;
  topics_count: number;
}

export interface SubjectTopic {
  id: UUID;
  section_id: UUID;
  name: string;
  description?: string;
  control_type: GradeType;
  order: number;
  topic_date?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  section: SubjectSection;
  grades_count: number;
}

export interface SectionFinalGrade {
  id: UUID;
  section_id: UUID;
  student_id: UUID;
  grade_value: number;
  is_manual: boolean;
  comment?: string;
  created_at: string;
  updated_at: string;
  section: SubjectSection;
  student: User;
}

// Homework types
export interface Homework {
  id: UUID;
  subject_id: UUID;
  teacher_id: UUID;
  title: string;
  description: string;
  attachment_path?: string;
  assigned_date: string;
  due_date: string;
  max_grade: number;
  status: HomeworkStatus;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  teacher: User;
  subject: Subject;
  classes: SchoolClass[];
  submissions_count: number;
  is_overdue: boolean;
}

export interface HomeworkCreate {
  subject_id: UUID;
  title: string;
  description: string;
  attachment_path?: string;
  due_date: string;
  max_grade?: number;
  class_ids?: UUID[];
}

export interface HomeworkUpdate {
  title?: string;
  description?: string;
  attachment_path?: string;
  due_date?: string;
  max_grade?: number;
  class_ids?: UUID[];
  is_active?: boolean;
}

export interface HomeworkSubmission {
  id: UUID;
  homework_id: UUID;
  student_id: UUID;
  answer_text?: string;
  attachment_path?: string;
  status: HomeworkSubmissionStatus;
  submitted_at?: string;
  is_late: boolean;
  grade_id?: UUID;
  teacher_comment?: string;
  graded_at?: string;
  created_at: string;
  updated_at: string;
  homework: Homework;
  student: User;
  grade?: Grade;
}

export interface HomeworkSubmissionCreate {
  homework_id: UUID;
  answer_text?: string;
  attachment_path?: string;
}

export interface HomeworkSubmissionGrade {
  grade_value: number;
  teacher_comment?: string;
}

// Attendance types
export interface Attendance {
  id: UUID;
  student_id: UUID;
  subject_id: UUID;
  teacher_id: UUID;
  status: AttendanceStatus;
  attendance_date: string;
  lesson_number: number;
  comment?: string;
  created_at: string;
  updated_at: string;
  student: User;
  teacher: User;
  subject: Subject;
}

// Sanction types
export interface Sanction {
  id: UUID;
  student_id: UUID;
  issued_by: UUID;
  sanction_type: SanctionType;
  reason: string;
  description?: string;
  behavior_points: number;
  valid_until?: string;
  is_active: boolean;
  revoked_by?: UUID;
  revoked_at?: string;
  revoke_reason?: string;
  created_at: string;
  updated_at: string;
  student: User;
  issued_by_user: User;
  revoked_by_user?: User;
}

export interface SanctionCreate {
  student_id: UUID;
  sanction_type: SanctionType;
  reason: string;
  description?: string;
  behavior_points?: number;
  valid_until?: string;
}

export interface SanctionUpdate {
  reason?: string;
  description?: string;
  behavior_points?: number;
  valid_until?: string;
}

// Schedule types
export interface Schedule {
  id: UUID;
  school_class_id: UUID;
  subject_id: UUID;
  teacher_id?: UUID;
  weekday: number;
  lesson_number: number;
  start_time: string;
  end_time: string;
  room_number?: string;
  valid_from: string;
  valid_until?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  school_class: SchoolClass;
  subject: Subject;
  teacher?: User;
  changes: ScheduleChange[];
}

export interface ScheduleCreate {
  school_class_id: UUID;
  subject_id: UUID;
  teacher_id?: UUID;
  weekday: number;
  lesson_number: number;
  start_time: string;
  end_time: string;
  room_number?: string;
  valid_from?: string;
  valid_until?: string;
  is_active?: boolean;
}

export interface ScheduleChange {
  id: UUID;
  schedule_id: UUID;
  change_type: ScheduleChangeType;
  change_date: string;
  substitute_teacher_id?: UUID;
  new_room_number?: string;
  new_start_time?: string;
  new_end_time?: string;
  reason?: string;
  created_by?: UUID;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  schedule: Schedule;
  substitute_teacher?: User;
  created_by_user?: User;
}

// Bell types
export interface Bell {
  id: UUID;
  lesson_number: number;
  start_time: string;
  end_time: string;
  break_duration: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Notification types
export interface Notification {
  id: UUID;
  recipient_id: UUID;
  notification_type: NotificationType;
  priority: NotificationPriority;
  title: string;
  message: string;
  related_object_type?: string;
  related_object_id?: string;
  link?: string;
  is_read: boolean;
  read_at?: string;
  sender_id?: UUID;
  created_at: string;
  recipient: User;
  sender?: User;
}

export interface NotificationSettings {
  id: UUID;
  user_id: UUID;
  notify_new_grade: boolean;
  notify_new_homework: boolean;
  notify_homework_due: boolean;
  notify_homework_graded: boolean;
  notify_attendance: boolean;
  notify_schedule_change: boolean;
  notify_announcements: boolean;
  notify_sanctions: boolean;
  notify_messages: boolean;
  email_notifications: boolean;
  email_digest: boolean;
  email_digest_frequency: 'daily' | 'weekly';
  created_at: string;
  updated_at: string;
}

// Announcement types
export interface Announcement {
  id: UUID;
  author_id: UUID;
  title: string;
  content: string;
  attachment_path?: string;
  target_audience: AnnouncementAudience;
  specific_grade_number?: number;
  is_important: boolean;
  is_pinned: boolean;
  published_at: string;
  expires_at?: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  author: User;
  specific_classes: SchoolClass[];
  is_expired: boolean;
  is_visible: boolean;
}

export interface AnnouncementCreate {
  title: string;
  content: string;
  attachment_path?: string;
  target_audience?: AnnouncementAudience;
  specific_grade_number?: number;
  specific_class_ids?: UUID[];
  is_important?: boolean;
  is_pinned?: boolean;
  expires_at?: string;
}

// Message types
export interface Message {
  id: UUID;
  sender_id: UUID;
  recipient_id: UUID;
  subject: string;
  body: string;
  attachment_path?: string;
  status: MessageStatus;
  read_at?: string;
  deleted_by_sender: boolean;
  deleted_by_recipient: boolean;
  reply_to_id?: UUID;
  created_at: string;
  sender: User;
  recipient: User;
  reply_to?: Message;
  replies?: Message[];
}

export interface MessageCreate {
  recipient_id: UUID;
  subject: string;
  body: string;
  attachment_path?: string;
  reply_to_id?: UUID;
}

// Audit types
export interface AuditLog {
  id: UUID;
  user_id?: UUID;
  action: AuditAction;
  model_name?: string;
  object_id?: string;
  description?: string;
  ip_address?: string;
  user_agent?: string;
  changes?: Record<string, unknown>;
  timestamp: string;
  user?: User;
}

// Pagination
export interface PaginationParams {
  page: number;
  page_size: number;
}

// Filter types
export interface DateRangeFilter {
  date_from?: string;
  date_to?: string;
}