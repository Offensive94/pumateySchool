"""
Audit Log API Routes.
"""

from typing import Optional, List
from uuid import UUID
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdmin,
    PaginationParams,
    AuditServiceDep,
)
from app.models import AuditLog, AuditActionEnum, User
from app.schemas import AuditLogResponse

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("", response_model=List[AuditLogResponse])
async def list_audit_logs(
    db: DbSession,
    pagination: PaginationParams,
    user_id: Optional[UUID] = Query(None),
    action: Optional[AuditActionEnum] = Query(None),
    model_name: Optional[str] = Query(None),
    date_from: Optional[date] = Query(None),
    date_to: Optional[date] = Query(None),
    current_user: User = Depends(RequireAdmin),,
):
):
    """List audit logs with filtering."""
    stmt = select(AuditLog)

    if user_id:
        stmt = stmt.where(AuditLog.user_id == user_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if model_name:
        stmt = stmt.where(AuditLog.model_name == model_name)
    if date_from:
        stmt = stmt.where(AuditLog.timestamp >= date_from)
    if date_to:
        # Add 1 day to include the end date
        from datetime import timedelta
        stmt = stmt.where(AuditLog.timestamp < date_to + timedelta(days=1))

    stmt = stmt.order_by(desc(AuditLog.timestamp))
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    logs = result.scalars().all()

    return [AuditLogResponse.model_validate(log) for log in logs]


async def get_audit_stats(
    db: DbSession,
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(RequireAdmin),,
):
):
    """Get audit statistics for dashboard."""
    from datetime import timedelta
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    # Total actions
    stmt = select(func.count(AuditLog.id)).where(AuditLog.timestamp >= cutoff)
    result = await db.execute(stmt)
    total = result.scalar()

    # By action
    stmt = select(AuditLog.action, func.count(AuditLog.id)).where(
        AuditLog.timestamp >= cutoff
    ).group_by(AuditLog.action)
    result = await db.execute(stmt)
    by_action = {row[0].value: row[1] for row in result.all()}

    # By model
    stmt = select(AuditLog.model_name, func.count(AuditLog.id)).where(
        AuditLog.timestamp >= cutoff,
        AuditLog.model_name.isnot(None),
    ).group_by(AuditLog.model_name)
    result = await db.execute(stmt)
    by_model = {row[0]: row[1] for row in result.all()}

    # Top users
    stmt = select(AuditLog.user_id, func.count(AuditLog.id)).where(
        AuditLog.timestamp >= cutoff,
        AuditLog.user_id.isnot(None),
    ).group_by(AuditLog.user_id).order_by(desc(func.count(AuditLog.id))).limit(10)
    result = await db.execute(stmt)
    top_users = []
    for row in result.all():
        user_stmt = select(User).where(User.id == row[0])
        user_result = await db.execute(user_stmt)
        user = user_result.scalar_one_or_none()
        top_users.append({
            "user_id": str(row[0]),
            "user_name": user.full_name if user else "Unknown",
            "actions": row[1],
        })

    return {
        "total_actions": total,
        "by_action": by_action,
        "by_model": by_model,
        "top_users": top_users,
        "period_days": days,
    }


async def get_user_activity(
    user_id: UUID,
    db: DbSession,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(100, ge=1, le=500),
    current_user: User = Depends(RequireAdmin),,
):
):
    """Get activity log for specific user."""
    audit_service = AuditService(db)
    logs = await audit_service.get_user_activity(user_id, days=days, limit=limit)
    return logs


async def get_entity_history(
    model_name: str,
    object_id: str,
    db: DbSession,
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(RequireAdmin),,
):
):
    """Get audit history for specific entity."""
    audit_service = AuditService(db)
    logs = await audit_service.get_entity_history(model_name, object_id, limit=limit)
    return logs


from sqlalchemy import func
from datetime import timezone