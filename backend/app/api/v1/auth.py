"""
Auth API Routes - Login, logout, token refresh, password reset.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request, Response
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import EmailStr

from app.api.deps import (
    DbSession,
    AuthServiceDep,
    ClientInfo,
    get_current_user,
    CurrentUser,
)
from app.schemas import (
    TokenResponse,
    LoginRequest,
    RefreshTokenRequest,
    UserPasswordReset,
    UserPasswordResetConfirm,
    UserResponse,
    UserPasswordChange,
)
from app.models import User

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    response: Response,
    credentials: LoginRequest,
    auth_service: AuthServiceDep,
    client_info: ClientInfo,
):
    """Login with email/username and password."""
    try:
        token_response = await auth_service.login(credentials, **client_info)

        # Set cookies
        response.set_cookie(
            key="access_token",
            value=token_response.access_token,
            httponly=True,
            secure=not True,  # settings.DEBUG
            samesite="lax",
            max_age=30 * 60,
        )
        response.set_cookie(
            key="refresh_token",
            value=token_response.refresh_token,
            httponly=True,
            secure=not True,
            samesite="lax",
            max_age=7 * 24 * 60 * 60,
        )

        return token_response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    auth_service: AuthServiceDep,
):
    """Refresh access token using refresh token."""
    try:
        return await auth_service.refresh_tokens(request)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))


@router.post("/logout")
async def logout(
    response: Response,
    current_user: CurrentUser,
    auth_service: AuthServiceDep,
    request: Request,
):
    """Logout - blacklist tokens."""
    # Get tokens from cookies or headers
    access_token = request.headers.get("Authorization", "").replace("Bearer ", "")
    refresh_token = request.cookies.get("refresh_token", "")

    await auth_service.logout(current_user.id, access_token, refresh_token)

    # Clear cookies
    response.delete_cookie(key="access_token")
    response.delete_cookie(key="refresh_token")

    return {"message": "Logged out successfully"}


@router.post("/password/reset")
async def request_password_reset(
    request: UserPasswordReset,
    auth_service: AuthServiceDep,
):
    """Request password reset email."""
    token = await auth_service.request_password_reset(request.email)
    if token:
        # In production, send email with token
        # For development, return token in response
        return {"message": "If email exists, reset token sent", "dev_token": token}
    return {"message": "If email exists, reset token sent"}


@router.post("/password/reset/confirm")
async def confirm_password_reset(
    request: UserPasswordResetConfirm,
    auth_service: AuthServiceDep,
):
    """Confirm password reset with token."""
    success = await auth_service.reset_password(request.token, request.new_password)
    if not success:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
    return {"message": "Password reset successful"}


@router.post("/password/change")
async def change_password(
    request: UserPasswordChange,
    current_user: CurrentUser,
    auth_service: AuthServiceDep,
):
    """Change password for authenticated user."""
    try:
        await auth_service.change_password(current_user.id, request.current_password, request.new_password)
        return {"message": "Password changed successfully"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUser):
    """Get current user profile."""
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    user_update: UserResponse,  # Using response schema for update
    current_user: CurrentUser,
    db: DbSession,
):
    """Update current user profile."""
    # Only allow updating certain fields
    allowed_fields = ["first_name", "last_name", "middle_name", "phone", "address", "bio"]
    for field in allowed_fields:
        if hasattr(user_update, field):
            value = getattr(user_update, field)
            if value is not None:
                setattr(current_user, field, value)

    await db.commit()
    await db.refresh(current_user)
    return current_user