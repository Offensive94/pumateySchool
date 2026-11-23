# Pumatey School — Modern School Management System

A full-stack school management platform built with **FastAPI** (Python) + **React** (TypeScript) + **PostgreSQL** + **Redis**.

## 🏗 Architecture

```
pumateySchool/
├── backend/                 # FastAPI Application
│   ├── app/
│   │   ├── core/           # Config, Database, Security
│   │   ├── models/         # SQLAlchemy Models (UUID PKs)
│   │   ├── schemas/        # Pydantic Schemas
│   │   ├── api/            # API Routes (v1)
│   │   ├── services/       # Business Logic
│   │   ├── repositories/   # Data Access Layer
│   │   ├── middleware/     # Custom Middleware
│   │   ├── utils/          # Helpers
│   │   └── main.py         # Entry Point
│   ├── alembic/            # Migrations
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/               # React + TypeScript + Vite
│   ├── src/
│   │   ├── components/     # Reusable UI Components
│   │   ├── pages/          # Page Components
│   │   ├── hooks/          # Custom Hooks
│   │   ├── services/       # API Client (TanStack Query)
│   │   ├── store/          # Zustand Stores
│   │   ├── types/          # TypeScript Types
│   │   ├── utils/          # Helpers
│   │   ├── layouts/        # Layout Components
│   │   └── styles/         # Tailwind CSS
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── Dockerfile
├── docker-compose.yml      # Full Stack Deployment
├── .env.example           # Environment Template
└── README.md
```

## ✨ Features

### For Students
- 📚 Electronic gradebook with statistics
- 📝 Homework viewing & submission (files + text)
- 📅 Schedule with week navigation
- 🔔 Real-time notifications
- 📊 Personal statistics & analytics

### For Teachers
- ✏️ Grade management (create, edit, delete)
- 📋 Homework creation with attachments
- 👥 Class & student management
- 📅 Schedule viewing
- ⚠️ Sanction issuance for own classes

### For Administration (Director, Deputy, Head Teacher)
- 👤 Full user CRUD (students, teachers, parents)
- 📚 Subject & teacher assignment management
- 📅 Schedule management + Excel import
- ⚠️ Sanction management (issue, resolve, delete)
- 📊 Analytics & reporting
- 📢 Announcements & messaging
- 🔍 Complete audit log

## 🛠 Tech Stack

### Backend
| Component | Technology |
|-----------|------------|
| Framework | FastAPI 0.115 |
| ORM | SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 16 |
| Cache/Queue | Redis 7 + Celery |
| Auth | JWT + bcrypt (passlib) |
| Validation | Pydantic 2 |
| Migrations | Alembic |
| File Upload | aiofiles |
| Excel | openpyxl |
| Rate Limiting | slowapi |
| Logging | structlog |

### Frontend
| Component | Technology |
|-----------|------------|
| Framework | React 18 + TypeScript |
| Build | Vite 5 |
| Styling | Tailwind CSS 3 |
| State | Zustand + TanStack Query |
| Forms | React Hook Form + Zod |
| Routing | React Router 6 |
| UI | Custom components + lucide-react |
| Notifications | sonner |
| Charts | Recharts |
| Drag & Drop | @dnd-kit |

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- OR: Python 3.11+, Node 20+, PostgreSQL 16, Redis 7

### Using Docker (Recommended)

```bash
# Clone repository
git clone <repository-url>
cd pumateySchool

# Configure environment
cp .env.example .env
# Edit .env with your values

# Start all services
docker-compose up -d --build

# Access:
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/api/docs
```

### Manual Development Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp ../.env.example .env
# Edit .env

# Run migrations
alembic upgrade head

# Start server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend
```bash
cd frontend
npm install

# Start dev server
npm run dev

# Access: http://localhost:5173
```

## 🔐 Default Credentials

After first run, create admin user:
```bash
cd backend
python -c "
import asyncio
from app.core.database import init_db, get_db_context
from app.models import User, RoleEnum
from app.core.security import get_password_hash

async def create_admin():
    async with get_db_context() as db:
        admin = User(
            email='admin@pumateyschool.com',
            username='admin',
            hashed_password=get_password_hash('admin123'),
            first_name='Администратор',
            last_name='Системы',
            role=RoleEnum.DIRECTOR,
            is_active=True,
            is_verified=True,
        )
        db.add(admin)
        await db.commit()
        print('Admin created: admin@pumateyschool.com / admin123')

asyncio.run(create_admin())
"
```

## 📁 Project Structure Details

### Backend Models (Key Entities)
- **User** — All roles with UUID PK, profiles (Teacher/Student/Parent)
- **SchoolClass** — Classes with grade, letter, academic year
- **Subject** — Subjects with codes, grade levels
- **TeacherSubject** — Teacher-Subject-Class assignments
- **Grade** — Grades 1-5 with types, topics, weights
- **SubjectSection/Topic** — Curriculum structure
- **Homework/Submission** — Assignments with file uploads
- **Schedule/ScheduleChange** — Timetable with substitutions
- **Sanction** — Disciplinary actions with behavior points
- **Notification/Announcement/Message** — Communication system
- **AuditLog** — Complete action tracking

### API Endpoints (v1)
```
/api/v1/
├── auth/           # Login, refresh, logout, password reset
├── users/          # User CRUD, profiles
├── grades/         # Grades, sections, final grades
├── homework/       # Homework, submissions, grading
├── schedule/       # Schedule, changes, bells, templates, Excel import
├── sanctions/      # Sanctions, history, stats
├── notifications/  # Notifications, announcements, messages
└── audit/          # Audit logs, stats
```

## 🔒 Security Features

- JWT tokens in httpOnly cookies
- Bcrypt password hashing
- Rate limiting (IP + user)
- CSRF protection
- CSP, HSTS, X-Frame-Options
- SQL injection prevention (ORM)
- Complete audit logging
- Role-based access control (RBAC)

## 📦 Deployment

### Production Checklist
- [ ] Set `DEBUG=false`
- [ ] Generate strong `SECRET_KEY` and `SESSION_SECRET_KEY`
- [ ] Configure PostgreSQL for production
- [ ] Set up Redis with persistence
- [ ] Configure SMTP for emails
- [ ] Set up HTTPS + HSTS
- [ ] Configure reverse proxy (Nginx)
- [ ] Set up monitoring (Sentry, Prometheus)
- [ ] Configure automated backups
- [ ] Run `alembic upgrade head` on deploy

### Docker Production
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## 🧪 Testing

```bash
# Backend
cd backend
pytest --cov=app --cov-report=html

# Frontend
cd frontend
npm run test
npm run test:ui

# E2E
npm run test:e2e
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

MIT License - see LICENSE file for details.

## 🙏 Acknowledgments

- FastAPI, React, Tailwind CSS communities
- All open-source libraries used in this project

---

**Pumatey School** — Built with ❤️ for modern education