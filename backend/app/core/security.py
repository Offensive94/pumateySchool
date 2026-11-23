from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any
from uuid import UUID
import secrets

from passlib.context import CryptContext
from jose import jwt, JWTError
from pydantic import BaseModel

from app.core.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenPayload(BaseModel):
    sub: str  # user ID (UUID as string)
    email: str
    role: str
    exp: int
    iat: int
    type: str  # "access" or "refresh"
    jti: str  # JWT ID for revocation


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def generate_jti() -> str:
    return secrets.token_urlsafe(16)


def create_token(
    subject: UUID,
    email: str,
    role: str,
    expires_delta: timedelta,
    token_type: str = "access",
) -> tuple[str, str]:
    """Create JWT token and return (token, jti)."""
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    jti = generate_jti()

    payload = {
        "sub": str(subject),
        "email": email,
        "role": role,
        "exp": int(expire.timestamp()),
        "iat": int(now.timestamp()),
        "type": token_type,
        "jti": jti,
    }

    token = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return token, jti


def create_access_token(user_id: UUID, email: str, role: str) -> tuple[str, str]:
    return create_token(
        subject=user_id,
        email=email,
        role=role,
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        token_type="access",
    )


def create_refresh_token(user_id: UUID, email: str, role: str) -> tuple[str, str]:
    return create_token(
        subject=user_id,
        email=email,
        role=role,
        expires_delta=timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        token_type="refresh",
    )


def create_password_reset_token(user_id: UUID, email: str) -> tuple[str, str]:
    return create_token(
        subject=user_id,
        email=email,
        role="password_reset",
        expires_delta=timedelta(hours=settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS),
        token_type="password_reset",
    )


def decode_token(token: str) -> Optional[TokenPayload]:
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return TokenPayload(**payload)
    except JWTError:
        return None


def verify_token(token: str, token_type: str = "access") -> Optional[TokenPayload]:
    payload = decode_token(token)
    if not payload:
        return None
    if payload.type != token_type:
        return None
    return payload


# Token blacklist for logout/revocation (in production, use Redis)
_token_blacklist: set[str] = set()


def blacklist_token(jti: str) -> None:
    _token_blacklist.add(jti)


def is_token_blacklisted(jti: str) -> bool:
    return jti in _token_blacklist


def clear_expired_blacklist() -> None:
    """Clean up old blacklisted tokens (call periodically)."""
    # In production, use Redis with TTL
    pass