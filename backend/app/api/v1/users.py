"""
Users API Routes - CRUD operations for users.
"""

from typing import Optional, List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdminDep,
    PaginationParams,
    AuditServiceDep,
    get_client_info,
    ClientInfo,
)
from app.models import User, RoleEnum, SchoolClass
from app.schemas import (
    UserResponse,
    UserCreate,
    UserUpdate,
    UserListResponse,
    UserPasswordChange,
    TeacherProfileCreate,
    TeacherProfileUpdate,
    TeacherProfileResponse,
    StudentProfileCreate,
    StudentProfileUpdate,
    StudentProfileResponse,
    ParentProfileCreate,
    ParentProfileUpdate,
    ParentProfileResponse,
    SchoolClassResponse,
)
from app.repositories import UserRepository

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserListResponse)
async def list_users(
    db: DbSession,
    pagination: PaginationParams,
    audit: AuditServiceDep,
    role: Optional[RoleEnum] = Query(None),
    search: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    current_user: RequireAdminDep = None,
):
    """List users with filtering and pagination."""
    user_repo = UserRepository(db)

    filters = {}
    if role:
        filters["role"] = role
    if is_active is not None:
        filters["is_active"] = is_active

    users = await user_repo.get_all(
        skip=pagination["offset"],
        limit=pagination["limit"],
        filters=filters,
    )

    # Apply search if provided
    if search:
        users = await user_repo.search(search, role=role.value if role else None, skip=pagination["offset"], limit=pagination["limit"])

    total = await user_repo.count(filters)

    return UserListResponse(
        users=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(total + pagination["page_size"] - 1) // pagination["page_size"],
    )


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    user_data: UserCreate,
    current_user: RequireAdminDep = None,
):
    """Create a new user."""
    user_repo = UserRepository(db)

    # Check uniqueness
    if await user_repo.get_by_email(user_data.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if user_data.username and await user_repo.get_by_username(user_data.username):
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=user_data.hashed_password,
        role=user_data.role,
        phone=user_data.phone,
        address=user_data.address,
        birth_date=user_data.birth_date,
        gender=user_data.gender,
        is_active=user_data.is_active,
    )

    await user_repo.create(user)
    await db.commit()
    await db.refresh(user)

    # Audit log
    await audit.log_action(
        user_id=current_user.id,
        action="create",
        entity_type="user",
        entity_id=user.id,
        new_values=user_data.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return user


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(
    current_user: CurrentUser,
):
    """Get current user profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    db: DbSession,
    audit: AuditServiceDep,
    user_data: UserUpdate,
    current_user: CurrentUser,
):
    """Update current user profile."""
    user_repo = UserRepository(db)

    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(current_user, field, value)

    await user_repo.update(current_user)
    await db.commit()
    await db.refresh(current_user)

    await audit.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="user",
        entity_id=current_user.id,
        new_values=update_data,
    )

    return current_user


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Get user by ID."""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    user_id: UUID,
    user_data: UserUpdate,
    current_user: RequireAdminDep = None,
):
    """Update user by ID."""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    old_values = user.model_dump()
    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(user, field, value)

    await user_repo.update(user)
    await db.commit()
    await db.refresh(user)

    await audit.log_action(
        user_id=current_user.id,
        action="update",
        entity_type="user",
        entity_id=user.id,
        old_values=old_values,
        new_values=update_data,
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Delete user by ID."""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    await user_repo.delete(user_id)
    await db.commit()

    await audit.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="user",
        entity_id=user_id,
        old_values=user.model_dump(),
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )


@router.post("/{user_id}/change-password", response_model=UserResponse)
async def change_password(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    password_data: UserPasswordChange,
    current_user: RequireAdminDep = None,
):
    """Change user password."""
    from app.core.security import get_password_hash, verify_password

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(password_data.old_password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Old password is incorrect")

    user.hashed_password = get_password_hash(password_data.new_password)
    await user_repo.update(user)
    await db.commit()
    await db.refresh(user)

    await audit.log_action(
        user_id=current_user.id,
        action="password_change",
        entity_type="user",
        entity_id=user.id,
        ip_address=None,
        user_agent=None,
    )

    return user


@router.get("/{user_id}/teacher-profile", response_model=TeacherProfileResponse)
async def get_teacher_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Get teacher profile."""
    from app.models import TeacherProfile
    from sqlalchemy import select

    stmt = select(TeacherProfile).where(TeacherProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Teacher profile not found")
    return profile


@router.post("/{user_id}/teacher-profile", response_model=TeacherProfileResponse)
async def create_teacher_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: TeacherProfileCreate,
    current_user: RequireAdminDep = None,
):
    """Create teacher profile."""
    from app.models import TeacherProfile

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = TeacherProfile(user_id=user_id, **profile_data.model_dump())
    db.add(profile)
    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.patch("/{user_id}/teacher-profile", response_model=TeacherProfileResponse)
async def update_teacher_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: TeacherProfileUpdate,
    current_user: RequireAdminDep = None,
):
    """Update teacher profile."""
    from app.models import TeacherProfile
    from sqlalchemy import select

    stmt = select(TeacherProfile).where(TeacherProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Teacher profile not found")

    update_data = profile_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.get("/{user_id}/student-profile", response_model=StudentProfileResponse)
async def get_student_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Get student profile."""
    from app.models import StudentProfile
    from sqlalchemy import select

    stmt = select(StudentProfile).where(StudentProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return profile


@router.post("/{user_id}/student-profile", response_model=StudentProfileResponse)
async def create_student_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: StudentProfileCreate,
    current_user: RequireAdminDep = None,
):
    """Create student profile."""
    from app.models import StudentProfile

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = StudentProfile(user_id=user_id, **profile_data.model_dump())
    db.add(profile)
    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.patch("/{user_id}/student-profile", response_model=StudentProfileResponse)
async def update_student_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: StudentProfileUpdate,
    current_user: RequireAdminDep = None,
):
    """Update student profile."""
    from app.models import StudentProfile
    from sqlalchemy import select

    stmt = select(StudentProfile).where(StudentProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Student profile not found")

    update_data = profile_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.get("/{user_id}/parent-profile", response_model=ParentProfileResponse)
async def get_parent_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    """Get parent profile."""
    from app.models import ParentProfile
    from sqlalchemy import select

    stmt = select(ParentProfile).where(ParentProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Parent profile not found")
    return profile


@router.post("/{user_id}/parent-profile", response_model=ParentProfileResponse)
async def create_parent_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: ParentProfileCreate,
    current_user: RequireAdminDep = None,
):
    """Create parent profile."""
    from app.models import ParentProfile

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    profile = ParentProfile(user_id=user_id, **profile_data.model_dump())
    db.add(profile)
    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.patch("/{user_id}/parent-profile", response_model=ParentProfileResponse)
async def update_parent_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: ParentProfileUpdate,
    current_user: RequireAdminDep = None,
):
    """Update parent profile."""
    from app.models import ParentProfile
    from sqlalchemy import select

    stmt = select(ParentProfile).where(ParentProfile.user_id == user_id)
    result = await db.execute(stmt)
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Parent profile not found")

    update_data = profile_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)

    await db.flush()
    await db.commit()
    await db.refresh(profile)

    return profile


@router.get("/classes/", response_model=List[SchoolClassResponse])
async def list_classes(
    db: DbSession,
    current_user: RequireAdminDep = None,
):
    """List all school classes."""
    from app.models import SchoolClass
    from sqlalchemy import select

    stmt = select(SchoolClass).order_by(SchoolClass.name)
    result = await db.execute(stmt)
    return result.scalars().all()

