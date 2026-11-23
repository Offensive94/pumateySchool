"""
Authentication Service - Business logic for auth operations.
"""

from datetime import datetime, timezone
from uuid import UUID
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    create_password_reset_token,
    verify_token,
    blacklist_token,
)
from app.models import User, RoleEnum
from app.schemas import TokenResponse, UserResponse, LoginRequest, RefreshTokenRequest
from app.repositories import UserRepository
from app.services.audit_service import AuditService


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.user_repo = UserRepository(db)
        self.audit = AuditService(db)

    async def authenticate(self, username: str, password: str) -> Optional[User]:
        """Authenticate user by email or username."""
        user = await self.user_repo.get_by_email_or_username(username)
        if not user:
            return None
        if not user.is_active:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user

    async def login(self, request: LoginRequest, ip_address: str, user_agent: str) -> TokenResponse:
        """Login user and return tokens."""
        user = await self.authenticate(request.username, request.password)
        if not user:
            await self.audit.log_failed_login(request.username, ip_address, user_agent)
            raise ValueError("Invalid credentials")

        # Update last login
        user.last_login = datetime.now(timezone.utc)
        await self.db.commit()

        # Create tokens
        access_token, access_jti = create_access_token(user.id, user.email, user.role.value)
        refresh_token, refresh_jti = create_refresh_token(user.id, user.email, user.role.value)

        # Log successful login
        await self.audit.log_login(user.id, ip_address, user_agent)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=30 * 60,  # 30 minutes
            user=UserResponse.model_validate(user),
        )

    async def refresh_tokens(self, request: RefreshTokenRequest) -> TokenResponse:
        """Refresh access token using refresh token."""
        payload = verify_token(request.refresh_token, "refresh")
        if not payload:
            raise ValueError("Invalid or expired refresh token")

        user = await self.user_repo.get_by_id(UUID(payload.sub))
        if not user or not user.is_active:
            raise ValueError("User not found or inactive")

        # Blacklist old refresh token
        blacklist_token(payload.jti)

        # Create new tokens
        access_token, access_jti = create_access_token(user.id, user.email, user.role.value)
        refresh_token, refresh_jti = create_refresh_token(user.id, user.email, user.role.value)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=30 * 60,
            user=UserResponse.model_validate(user),
        )

    async def logout(self, user_id: UUID, access_token: str, refresh_token: str) -> None:
        """Logout user - blacklist tokens."""
        access_payload = verify_token(access_token, "access")
        if access_payload:
            blacklist_token(access_payload.jti)

        refresh_payload = verify_token(refresh_token, "refresh")
        if refresh_payload:
            blacklist_token(refresh_payload.jti)

        await self.audit.log_logout(user_id)

    async def change_password(self, user_id: UUID, current_password: str, new_password: str) -> None:
        """Change user password."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        if not verify_password(current_password, user.hashed_password):
            raise ValueError("Current password is incorrect")

        user.hashed_password = get_password_hash(new_password)
        await self.db.commit()

        await self.audit.log_password_change(user_id)

    async def request_password_reset(self, email: str) -> Optional[str]:
        """Request password reset - returns token (in production, send via email)."""
        user = await self.user_repo.get_by_email(email)
        if not user:
            # Don't reveal if email exists
            return None

        token, _ = create_password_reset_token(user.id, user.email)
        # In production: send email with token
        return token

    async def reset_password(self, token: str, new_password: str) -> bool:
        """Reset password using token."""
        payload = verify_token(token, "password_reset")
        if not payload:
            return False

        user = await self.user_repo.get_by_id(UUID(payload.sub))
        if not user:
            return False

        user.hashed_password = get_password_hash(new_password)
        await self.db.commit()

        await self.audit.log_password_reset(user.id)
        return True

    async def get_current_user(self, token: str) -> Optional[User]:
        """Get current user from access token."""
        payload = verify_token(token, "access")
        if not payload:
            return None

        if blacklist_token(payload.jti):
            return None

        user = await self.user_repo.get_by_id(UUID(payload.sub))
        if not user or not user.is_active:
            return None

        return user