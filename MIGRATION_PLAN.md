# Migration Plan: Django → FastAPI + React

## 🎯 Goal
Single unified FastAPI backend + React (TypeScript) frontend. Remove Django entirely.

---

## 📋 What Django has that FastAPI lacks

### Models to Migrate
| Django Model | FastAPI Status | Action |
|--------------|----------------|--------|
| `User` (UUID, custom manager) | ✅ Exists (but int PK) | Migrate to UUID, add all methods |
| `TeacherProfile` | ❌ Missing | Add |
| `StudentProfile` | ❌ Missing | Add |
| `ParentProfile` | ❌ Missing | Add |
| `SchoolClass` | ❌ Missing (only `class_name` string) | Add full model |
| `Subject` | ✅ Exists | Enhance with code, grade_levels, hours |
| `TeacherSubject` | ❌ Missing (only FK on Subject) | Add M2M with classes, dates |
| `StudentClass` | ❌ Missing | Add enrollment history |
| `Grade` | ✅ Exists | Add grade_type, topic_link, weight |
| `SubjectSection` | ❌ Missing | Add sections per subject/class |
| `SubjectTopic` | ❌ Missing | Add topics per section |
| `SectionFinalGrade` | ❌ Missing | Add final grades per section |
| `Homework` | ✅ Exists | Add M2M classes, attachment, max_grade |
| `HomeworkSubmission` | ✅ Exists | Add status, teacher_comment, graded_at |
| `Attendance` | ❌ Missing | Add full model |
| `Sanction` | ✅ Exists | Align types, add revoke logic |
| `Schedule` | ✅ Exists | Align with ScheduleEntry, add valid_from/until |
| `ScheduleChange` | ❌ Missing | Add substitutions/cancellations |
| `Bell` | ❌ Missing | Add bell schedule |
| `ScheduleTemplate` | ❌ Missing | Add JSON templates |
| `Notification` | ✅ Exists | Add priority, sender, link, related_object |
| `Announcement` | ❌ Missing | Add target audience, pinning, expiry |
| `Message` | ❌ Missing | Add private messaging |
| `NotificationSettings` | ❌ Missing | Add per-user notification prefs |
| `AuditLog` | ✅ Exists | Align fields (model_name, object_id, changes JSON) |

### Features to Migrate
- [ ] Role-based permissions (more granular)
- [ ] Email notifications (console backend → configurable)
- [ ] Django Admin → Custom admin panel in React
- [ ] Signals → SQLAlchemy events / service layer
- [ ] Middleware (rate limit, audit) → Already exists, enhance
- [ ] Logging config → Keep, enhance

---

## 🏗 New Architecture

```
pumateySchool/
├── backend/                 # FastAPI app
│   ├── app/
│   │   ├── core/           # Config, security, database
│   │   ├── models/         # SQLAlchemy models (UUID PKs)
│   │   ├── schemas/        # Pydantic schemas (request/response)
│   │   ├── api/            # API routes (v1)
│   │   ├── services/       # Business logic
│   │   ├── repositories/   # Data access layer
│   │   ├── middleware/     # Custom middleware
│   │   ├── utils/          # Helpers
│   │   ├── tasks/          # Background tasks (Celery later)
│   │   └── main.py
│   ├── alembic/            # Migrations
│   ├── tests/
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── Dockerfile
├── frontend/               # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/     # Reusable UI components
│   │   ├── pages/          # Page components
│   │   ├── hooks/          # Custom hooks
│   │   ├── services/       # API client (TanStack Query)
│   │   ├── store/          # Zustand/Redux
│   │   ├── types/          # TypeScript types
│   │   ├── utils/          # Helpers
│   │   ├── layouts/        # Layout components
│   │   └── styles/         # Tailwind/CSS
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 🔧 Implementation Phases

### Phase 1: Backend Foundation (Week 1)
- [ ] Project structure setup
- [ ] Config (Pydantic Settings v2)
- [ ] Database (async SQLAlchemy 2.0, UUID PKs)
- [ ] All models migrated from Django
- [ ] Alembic setup + initial migration
- [ ] Auth system (JWT, refresh tokens, roles)
- [ ] Middleware (CORS, security headers, rate limit, audit)
- [ ] Pydantic schemas for all models

### Phase 2: API Layer (Week 2)
- [ ] RESTful API v1 with proper versioning
- [ ] All CRUD endpoints for each resource
- [ ] Role-based access control (dependencies)
- [ ] Filtering, pagination, sorting
- [ ] File upload (homework, avatars, attachments)
- [ ] Excel import/export for schedule
- [ ] WebSocket for real-time notifications
- [ ] Email service (template-based)

### Phase 3: Frontend Foundation (Week 3)
- [ ] Vite + React 18 + TypeScript
- [ ] Tailwind CSS + shadcn/ui components
- [ ] TanStack Query for server state
- [ ] React Router v6 + lazy loading
- [ ] Zustand for client state (auth, UI)
- [ ] Axios/API client with interceptors
- [ ] Auth flow (login, register, password reset)
- [ ] Role-based routing/navigation

### Phase 4: Feature Pages (Week 4-5)
- [ ] Dashboard (role-specific)
- [ ] Grades (diary, management, stats)
- [ ] Homework (create, submit, grade)
- [ ] Schedule (view, edit, Excel import)
- [ ] Users management (CRUD, profiles)
- [ ] Subjects & Teacher assignments
- [ ] Sanctions (issue, history, resolve)
- [ ] Attendance
- [ ] Notifications center
- [ ] Announcements
- [ ] Messages (chat-like)
- [ ] Audit log viewer
- [ ] Settings (profile, notifications)

### Phase 5: Polish & Deploy (Week 6)
- [ ] E2E tests (Playwright)
- [ ] Unit/integration tests (pytest, vitest)
- [ ] CI/CD (GitHub Actions)
- [ ] Docker production setup
- [ ] Monitoring (Sentry, Prometheus)
- [ ] Performance optimization
- [ ] Documentation (OpenAPI, Storybook)

---

## 🐛 Known Bugs to Fix

| Bug | Location | Fix |
|-----|----------|-----|
| Int PK vs UUID inconsistency | All models | Use UUID everywhere |
| No refresh token rotation | Auth | Implement refresh tokens with rotation |
| Rate limit per IP only | Middleware | Add per-user limits |
| No file validation | Homework upload | Validate MIME, size, sanitize names |
| Excel import creates duplicate subjects | Schedule upload | Upsert by name/code |
| No cascade delete rules | Models | Define proper FK cascades |
| Audit log missing on bulk ops | AuditService | Add bulk operation logging |
| Notification spam on grade create | NotificationService | Batch/queue notifications |
| No soft delete | All models | Add `deleted_at` + filter |
| Timezone issues | DateTime fields | Use UTC everywhere, convert on display |
| No API versioning | Routes | Add `/api/v1/` prefix |
| CORS too permissive | main.py | Restrict to frontend origin |
| No request validation | Pydantic | Add strict schemas |
| Password reset not implemented | Auth | Add email token flow |

---

## 🎨 Role Matrix (Enhanced)

| Permission | Director | Deputy | HeadTeacher | Accountant | Teacher | Student | Parent |
|------------|:--------:|:------:|:-----------:|:----------:|:-------:|:-------:|:------:|
| **Users** | | | | | | | |
| Create any user | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Create students only | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Edit any user | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Delete user | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| View all users | ✅ | ✅ | ✅ | ✅ | Own class | Own | Own kids |
| Reset password | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Grades** | | | | | | | |
| Create any grade | ✅ | ✅ | ✅ | ❌ | Own subjects | ❌ | ❌ |
| Edit any grade | ✅ | ✅ | ✅ | ❌ | Own (24h) | ❌ | ❌ |
| Delete grade | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| View all grades | ✅ | ✅ | ✅ | ❌ | Own subjects | Own | Own kids |
| **Homework** | | | | | | | |
| Create homework | ✅ | ✅ | ✅ | ❌ | Own subjects | ❌ | ❌ |
| Grade submissions | ✅ | ✅ | ✅ | ❌ | Own subjects | ❌ | ❌ |
| View all homework | ✅ | ✅ | ✅ | ❌ | Own subjects | Own class | Own kids |
| **Schedule** | | | | | | | |
| Manage schedule | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| View schedule | ✅ | ✅ | ✅ | ✅ | Own subjects | Own class | Own kids |
| Excel import | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Sanctions** | | | | | | | |
| Issue sanction | ✅ | ✅ | ✅ | ❌ | ⚠️ Own class | ❌ | ❌ |
| Resolve sanction | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Delete sanction | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| View all sanctions | ✅ | ✅ | ✅ | ❌ | Own class | Own | Own kids |
| **Attendance** | | | | | | | |
| Mark attendance | ✅ | ✅ | ✅ | ❌ | Own subjects | ❌ | ❌ |
| View attendance | ✅ | ✅ | ✅ | ❌ | Own subjects | Own | Own kids |
| **Subjects** | | | | | | | |
| Manage subjects | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Assign teachers | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Reports** | | | | | | | |
| View analytics | ✅ | ✅ | ✅ | ✅ | Own class | ❌ | ❌ |
| Export data | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| **Audit** | | | | | | | |
| View audit log | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Announcements** | | | | | | | |
| Create announcement | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Pin announcement | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Messages** | | | | | | | |
| Send to anyone | ✅ | ✅ | ✅ | ❌ | Students/Parents | Teachers | Teachers |
| **Settings** | | | | | | | |
| Manage notification prefs | Own | Own | Own | Own | Own | Own | Own |

---

## 📦 Dependencies

### Backend (Python 3.11+)
```txt
# Core
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.2
asyncpg==0.29.0
pydantic==2.9.2
pydantic-settings==2.5.2
python-dotenv==1.0.1

# Auth
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9

# Security
slowapi==0.1.9
itsdangerous==2.2.0
email-validator==2.2.0

# Files
aiofiles==24.1.0
openpyxl==3.1.5
python-magic==0.4.27

# Background
redis==5.0.8
celery==5.4.0

# Utils
httpx==0.27.2
tenacity==8.3.0
structlog==24.4.0

# Dev
pytest==8.3.3
pytest-asyncio==0.23.3
httpx==0.27.2
faker==25.3.0
```

### Frontend (Node 20+)
```json
{
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.26.2",
    "@tanstack/react-query": "^5.56.0",
    "axios": "^1.7.7",
    "zustand": "^5.0.0",
    "react-hook-form": "^7.53.0",
    "@hookform/resolvers": "^3.9.0",
    "zod": "^3.23.8",
    "date-fns": "^4.1.0",
    "clsx": "^2.1.1",
    "tailwind-merge": "^2.5.2",
    "lucide-react": "^0.441.0",
    "sonner": "^1.5.0",
    "@dnd-kit/core": "^6.1.0",
    "@dnd-kit/sortable": "^8.0.0",
    "@dnd-kit/utilities": "^3.2.2",
    "recharts": "^2.12.7",
    "xlsx": "^0.18.5"
  },
  "devDependencies": {
    "@types/react": "^18.3.8",
    "@types/react-dom": "^18.3.0",
    "@vitejs/plugin-react": "^4.3.1",
    "typescript": "^5.6.2",
    "vite": "^5.4.6",
    "tailwindcss": "^3.4.10",
    "postcss": "^8.4.47",
    "autoprefixer": "^10.4.20",
    "eslint": "^9.10.0",
    "prettier": "^3.3.3",
    "vitest": "^2.1.1",
    "@testing-library/react": "^16.0.1",
    "playwright": "^1.47.2"
  }
}
```

---

## 🚀 Quick Start Commands

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
python -m app.main

# Frontend
cd frontend
npm install
npm run dev

# Docker (full stack)
docker-compose up -d --build
```

---

## ✅ Verification Checklist

- [ ] All Django models migrated with UUID PKs
- [ ] All relationships properly defined (FK, M2M, cascades)
- [ ] Alembic migrations generate cleanly
- [ ] Auth works: login, refresh, logout, password reset
- [ ] RBAC enforced on all endpoints
- [ ] File uploads work with validation
- [ ] Excel import creates/updates correctly
- [ ] Real-time notifications via WebSocket
- [ ] Frontend builds without TypeScript errors
- [ ] All pages render correctly per role
- [ ] API docs (Swagger) accessible
- [ ] Tests pass (backend + frontend)
- [ ] Docker compose brings up full stack