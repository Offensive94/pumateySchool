
"""
Users API Routes - CRUD operations for users.
"""

from typing import Optional, List, Type
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdminDep,
    PaginationParams,
    AuditServiceDep,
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
from app.core.security import get_password_hash, verify_password

from app.models import TeacherProfile, StudentProfile, ParentProfile


router = APIRouter(prefix="/users", tags=["users"])


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def apply_updates(instance, update_data: dict):
    """Apply validated updates to an ORM object."""
    for field, value in update_data.items():
        setattr(instance, field, value)


def profile_not_found():
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Profile not found",
    )


# --------------------------------------------------
# USERS
# --------------------------------------------------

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

    if role is not None:
        filters["role"] = role

    if is_active is not None:
        filters["is_active"] = is_active

    # Apply all filters consistently.
    if search:
        users = await user_repo.search(
            search,
            role=role.value if role else None,
            skip=pagination["offset"],
            limit=pagination["limit"],
        )

        # Search repository must support is_active filtering
        # for complete filtering consistency.
        if is_active is not None:
            users = [
                user for user in users
                if user.is_active == is_active
            ]

        # Count must include the same search and filters.
        # Prefer implementing this in the repository.
        total = await user_repo.count(filters)

    else:
        users = await user_repo.get_all(
            skip=pagination["offset"],
            limit=pagination["limit"],
            filters=filters,
        )

        total = await user_repo.count(filters)

    return UserListResponse(
        users=[
            UserResponse.model_validate(user)
            for user in users
        ],
        total=total,
        page=pagination["page"],
        page_size=pagination["page_size"],
        total_pages=(
            (total + pagination["page_size"] - 1)
            // pagination["page_size"]
        ),
    )


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    db: DbSession,
    audit: AuditServiceDep,
    client_info: ClientInfo,
    user_data: UserCreate,
    current_user: RequireAdminDep = None,
):
    """Create a new user."""

    user_repo = UserRepository(db)

    if await user_repo.get_by_email(user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )

    if (
        user_data.username
        and await user_repo.get_by_username(user_data.username)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken",
        )

    user = User(
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=get_password_hash(user_data.password),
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

    await audit.log_action(
        user_id=current_user.id,
        action="create",
        entity_type="user",
        entity_id=user.id,
        new_values={
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "role": user.role.value if user.role else None,
        },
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

    # Users cannot change their role, status or password here.
    forbidden_fields = {
        "role",
        "is_active",
        "hashed_password",
        "password",
    }

    for field in forbidden_fields:
        update_data.pop(field, None)

    apply_updates(current_user, update_data)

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


# --------------------------------------------------
# SCHOOL CLASSES
# Keep static routes before /{user_id}
# --------------------------------------------------

@router.get("/classes/", response_model=List[SchoolClassResponse])
async def list_classes(
    db: DbSession,
    current_user: RequireAdminDep = None,
):
    """List all school classes."""

    stmt = select(SchoolClass).order_by(SchoolClass.name)

    result = await db.execute(stmt)

    return result.scalars().all()


# --------------------------------------------------
# USER BY ID
# --------------------------------------------------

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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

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
    """Update user by ID. Admin only."""

    user_repo = UserRepository(db)

    user = await user_repo.get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    old_values = {
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.value if user.role else None,
        "is_active": user.is_active,
    }

    update_data = user_data.model_dump(exclude_unset=True)

    # Password changes must use a dedicated endpoint.
    update_data.pop("hashed_password", None)
    update_data.pop("password", None)

    apply_updates(user, update_data)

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


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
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
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    old_values = {
        "email": user.email,
        "username": user.username,
        "full_name": user.full_name,
        "role": user.role.value if user.role else None,
    }

    await user_repo.delete(user_id)
    await db.commit()

    await audit.log_action(
        user_id=current_user.id,
        action="delete",
        entity_type="user",
        entity_id=user_id,
        old_values=old_values,
        ip_address=client_info.get("ip_address"),
        user_agent=client_info.get("user_agent"),
    )

    return None


# --------------------------------------------------
# CHANGE PASSWORD
# --------------------------------------------------

@router.post(
    "/{user_id}/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def change_password(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    password_data: UserPasswordChange,
    current_user: RequireAdminDep = None,
):
    """Change user password."""

    user_repo = UserRepository(db)

    user = await user_repo.get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if not verify_password(
        password_data.old_password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Old password is incorrect",
        )

    user.hashed_password = get_password_hash(
        password_data.new_password
    )

    await user_repo.update(user)
    await db.commit()

    await audit.log_action(
        user_id=current_user.id,
        action="password_change",
        entity_type="user",
        entity_id=user.id,
    )

    return None


# --------------------------------------------------
# GENERIC PROFILE HELPERS
# --------------------------------------------------

async def get_profile(
    db: AsyncSession,
    model: Type,
    user_id: UUID,
):
    stmt = select(model).where(model.user_id == user_id)

    result = await db.execute(stmt)

    profile = result.scalar_one_or_none()

    if not profile:
        profile_not_found()

    return profile


async def create_profile(
    db: AsyncSession,
    user_id: UUID,
    model: Type,
    profile_data,
):
    user_repo = UserRepository(db)

    user = await user_repo.get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    existing = await get_existing_profile(
        db,
        model,
        user_id,
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Profile already exists",
        )

    profile = model(
        user_id=user_id,
        **profile_data.model_dump(),
    )

    db.add(profile)

    await db.commit()
    await db.refresh(profile)

    return profile


async def get_existing_profile(
    db: AsyncSession,
    model: Type,
    user_id: UUID,
):
    stmt = select(model).where(model.user_id == user_id)

    result = await db.execute(stmt)

    return result.scalar_one_or_none()


async def update_profile(
    db: AsyncSession,
    model: Type,
    user_id: UUID,
    profile_data,
):
    profile = await get_profile(
        db,
        model,
        user_id,
    )

    update_data = profile_data.model_dump(
        exclude_unset=True
    )

    apply_updates(profile, update_data)

    await db.commit()
    await db.refresh(profile)

    return profile


# --------------------------------------------------
# TEACHER PROFILE
# --------------------------------------------------

@router.get(
    "/{user_id}/teacher-profile",
    response_model=TeacherProfileResponse,
)
async def get_teacher_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    return await get_profile(
        db,
        TeacherProfile,
        user_id,
    )


@router.post(
    "/{user_id}/teacher-profile",
    response_model=TeacherProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_teacher_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: TeacherProfileCreate,
    current_user: RequireAdminDep = None,
):
    return await create_profile(
        db,
        user_id,
        TeacherProfile,
        profile_data,
    )


@router.patch(
    "/{user_id}/teacher-profile",
    response_model=TeacherProfileResponse,
)
async def update_teacher_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: TeacherProfileUpdate,
    current_user: RequireAdminDep = None,
):
    return await update_profile(
        db,
        TeacherProfile,
        user_id,
        profile_data,
    )


# --------------------------------------------------
# STUDENT PROFILE
# --------------------------------------------------

@router.get(
    "/{user_id}/student-profile",
    response_model=StudentProfileResponse,
)
async def get_student_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    return await get_profile(
        db,
        StudentProfile,
        user_id,
    )


@router.post(
    "/{user_id}/student-profile",
    response_model=StudentProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_student_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: StudentProfileCreate,
    current_user: RequireAdminDep = None,
):
    return await create_profile(
        db,
        user_id,
        StudentProfile,
        profile_data,
    )


@router.patch(
    "/{user_id}/student-profile",
    response_model=StudentProfileResponse,
)
async def update_student_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: StudentProfileUpdate,
    current_user: RequireAdminDep = None,
):
    return await update_profile(
        db,
        StudentProfile,
        user_id,
        profile_data,
    )


# --------------------------------------------------
# PARENT PROFILE
# --------------------------------------------------

@router.get(
    "/{user_id}/parent-profile",
    response_model=ParentProfileResponse,
)
async def get_parent_profile(
    db: DbSession,
    user_id: UUID,
    current_user: RequireAdminDep = None,
):
    return await get_profile(
        db,
        ParentProfile,
        user_id,
    )


@router.post(
    "/{user_id}/parent-profile",
    response_model=ParentProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_parent_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: ParentProfileCreate,
    current_user: RequireAdminDep = None,
):
    return await create_profile(
        db,
        user_id,
        ParentProfile,
        profile_data,
    )


@router.patch(
    "/{user_id}/parent-profile",
    response_model=ParentProfileResponse,
)
async def update_parent_profile(
    db: DbSession,
    audit: AuditServiceDep,
    user_id: UUID,
    profile_data: ParentProfileUpdate,
    current_user: RequireAdminDep = None,
):
    return await update_profile(
        db,
        ParentProfile,
        user_id,
        profile_data,
    )
