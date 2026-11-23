"""
FastAPI Dependencies for authentication, authorization, and common params.
"""

from typing import Optional, Annotated
from uuid import UUID
from fastapi import Depends, HTTPException, status, Header, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_token, verify_password, get_password_hash
from app.models import User, RoleEnum
from app.repositories import UserRepository
from app.services.auth_service import AuthService
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService


# Database dependency
DbSession = Annotated[AsyncSession, Depends(get_db)]


# Current user dependency
async def get_current_user(
    db: DbSession,
    authorization: Optional[str] = Header(None),
) -> User:
    """Get current authenticated user from JWT token."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization[7:]
    payload = verify_token(token, "access")
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(UUID(payload.sub))
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


# Optional current user (for public endpoints that can benefit from auth)
async def get_optional_current_user(
    db: DbSession,
    authorization: Optional[str] = Header(None),
) -> Optional[User]:
    if not authorization or not authorization.startswith("Bearer "):
        return None

    token = authorization[7:]
    payload = verify_token(token, "access")
    if not payload:
        return None

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(UUID(payload.sub))
    if not user or not user.is_active:
        return None

    return user


OptionalCurrentUser = Annotated[Optional[User], Depends(get_optional_current_user)]


# Role-based dependencies
def require_role(*allowed_roles: RoleEnum):
    """Dependency factory for role-based access control."""

    async def role_checker(current_user: CurrentUser) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {[r.value for r in allowed_roles]}",
            )
        return current_user

    return role_checker


# Common role dependencies
RequireAdmin = Depends(require_role(RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER))
RequireDirector = Depends(require_role(RoleEnum.DIRECTOR))
RequireTeacherOrAdmin = Depends(require_role(RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER, RoleEnum.TEACHER))
RequireTeacher = Depends(require_role(RoleEnum.TEACHER))
RequireStudent = Depends(require_role(RoleEnum.STUDENT))
RequireParent = Depends(require_role(RoleEnum.PARENT))

# Properly typed role dependencies for use in function signatures
RequireAdminDep = Annotated[User, Depends(require_role(RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER))]
RequireDirectorDep = Annotated[User, Depends(require_role(RoleEnum.DIRECTOR))]
RequireTeacherOrAdminDep = Annotated[User, Depends(require_role(RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER, RoleEnum.TEACHER))]
RequireTeacherDep = Annotated[User, Depends(require_role(RoleEnum.TEACHER))]
RequireStudentDep = Annotated[User, Depends(require_role(RoleEnum.STUDENT))]
RequireParentDep = Annotated[User, Depends(require_role(RoleEnum.PARENT))]


# Pagination dependencies
async def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
) -> dict:
    return {"page": page, "page_size": page_size, "offset": (page - 1) * page_size, "limit": page_size}


PaginationParams = Annotated[dict, Depends(get_pagination_params)]


# Service dependencies
def get_auth_service(db: DbSession) -> AuthService:
    return AuthService(db)


def get_audit_service(db: DbSession) -> AuditService:
    return AuditService(db)


def get_notification_service(db: DbSession) -> NotificationService:
    return NotificationService(db)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
AuditServiceDep = Annotated[AuditService, Depends(get_audit_service)]
NotificationServiceDep = Annotated[NotificationService, Depends(get_notification_service)]


# Client info dependency
async def get_client_info(request: Request) -> dict:
    return {
        "ip_address": request.client.host if request.client else None,
        "user_agent": request.headers.get("user-agent"),
    }


ClientInfo = Annotated[dict, Depends(get_client_info)]