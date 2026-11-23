"""
Notifications, Announcements, Messages API Routes.
"""

from typing import Optional, List
from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import (
    DbSession,
    CurrentUser,
    RequireAdmin,
    RequireTeacherOrAdmin,
    PaginationParams,
    AuditServiceDep,
    NotificationServiceDep,
    ClientInfo,
)
from app.models import (
    Notification,
    NotificationTypeEnum,
    NotificationPriorityEnum,
    Announcement,
    AnnouncementAudienceEnum,
    Message,
    MessageStatusEnum,
    User,
    SchoolClass,
    NotificationSettings,
    RoleEnum,
)
from app.schemas import (
    NotificationResponse,
    NotificationSettingsResponse,
    NotificationSettingsUpdate,
    AnnouncementResponse,
    AnnouncementCreate,
    AnnouncementUpdate,
    MessageResponse,
    MessageCreate,
    MessageUpdate,
)

router = APIRouter(prefix="/notifications", tags=["notifications"])


# ==================== NOTIFICATIONS ====================

@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    unread_only: bool = Query(False),
    notification_type: Optional[NotificationTypeEnum] = Query(None),
):
    """List user's notifications."""
    notification_service = NotificationService(db)
    notifications = await notification_service.get_user_notifications(
        current_user.id,
        unread_only=unread_only,
        limit=pagination["limit"],
        offset=pagination["offset"],
    )
    return notifications


@router.get("/unread-count")
async def get_unread_count(
    db: DbSession,
    current_user: CurrentUser,
):
    """Get unread notification count."""
    notification_service = NotificationService(db)
    count = await notification_service.get_unread_count(current_user.id)
    return {"count": count}


@router.post("/{notification_id}/read")
async def mark_notification_read(
    notification_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Mark notification as read."""
    notification_service = NotificationService(db)
    success = await notification_service.mark_as_read(notification_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Marked as read"}


@router.post("/read-all")
async def mark_all_notifications_read(
    db: DbSession,
    current_user: CurrentUser,
):
    """Mark all notifications as read."""
    notification_service = NotificationService(db)
    count = await notification_service.mark_all_as_read(current_user.id)
    return {"message": f"Marked {count} notifications as read"}


@router.delete("/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Delete notification."""
    notification_service = NotificationService(db)
    success = await notification_service.delete_notification(notification_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")


@router.get("/settings", response_model=NotificationSettingsResponse)
async def get_notification_settings(
    db: DbSession,
    current_user: CurrentUser,
):
    """Get user's notification settings."""
    stmt = select(NotificationSettings).where(NotificationSettings.user_id == current_user.id)
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()
    if not settings:
        # Create default settings
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)
        await db.commit()
        await db.refresh(settings)
    return NotificationSettingsResponse.model_validate(settings)


@router.patch("/settings", response_model=NotificationSettingsResponse)
async def update_notification_settings(
    db: DbSession,
    current_user: CurrentUser,
    settings_data: NotificationSettingsUpdate,
):
    """Update user's notification settings."""
    stmt = select(NotificationSettings).where(NotificationSettings.user_id == current_user.id)
    result = await db.execute(stmt)
    settings = result.scalar_one_or_none()
    if not settings:
        settings = NotificationSettings(user_id=current_user.id)
        db.add(settings)

    for field, value in settings_data.model_dump(exclude_unset=True).items():
        setattr(settings, field, value)

    await db.commit()
    await db.refresh(settings)
    return NotificationSettingsResponse.model_validate(settings)


# ==================== ANNOUNCEMENTS ====================

announcements_router = APIRouter(prefix="/announcements", tags=["announcements"])


@announcements_router.get("", response_model=List[AnnouncementResponse])
async def list_announcements(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    active_only: bool = Query(True),
):
    """List announcements visible to current user."""
    stmt = select(Announcement)

    if active_only:
        stmt = stmt.where(Announcement.is_active == True)
        stmt = stmt.where(
            or_(
                Announcement.expires_at.is_(None),
                Announcement.expires_at > datetime.now(timezone.utc),
            )
        )

    # Filter by audience
    if current_user.role == RoleEnum.STUDENT:
        # Get student's class
        from app.models import StudentClass
        stmt_sc = select(StudentClass).where(
            StudentClass.student_id == current_user.id,
            StudentClass.is_active == True,
        )
        result = await db.execute(stmt_sc)
        student_class = result.scalar_one_or_none()

        audience_conditions = [
            Announcement.target_audience.in_([
                AnnouncementAudienceEnum.ALL,
                AnnouncementAudienceEnum.STUDENTS,
            ]),
        ]
        if student_class:
            audience_conditions.append(
                and_(
                    Announcement.target_audience == AnnouncementAudienceEnum.SPECIFIC_CLASS,
                    Announcement.specific_classes.any(SchoolClass.id == student_class.school_class_id),
                )
            )
            audience_conditions.append(
                and_(
                    Announcement.target_audience == AnnouncementAudienceEnum.SPECIFIC_GRADE,
                    Announcement.specific_grade_number == student_class.school_class.grade_number,
                )
            )
        stmt = stmt.where(or_(*audience_conditions))

    elif current_user.role == RoleEnum.TEACHER:
        stmt = stmt.where(
            Announcement.target_audience.in_([
                AnnouncementAudienceEnum.ALL,
                AnnouncementAudienceEnum.TEACHERS,
                AnnouncementAudienceEnum.STAFF,
            ])
        )
    elif current_user.role == RoleEnum.PARENT:
        stmt = stmt.where(
            Announcement.target_audience.in_([
                AnnouncementAudienceEnum.ALL,
                AnnouncementAudienceEnum.PARENTS,
            ])
        )
    else:
        # Admins see all
        pass

    stmt = stmt.order_by(Announcement.is_pinned.desc(), Announcement.published_at.desc())
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    announcements = result.scalars().all()

    # Add computed fields
    response = []
    for a in announcements:
        resp = AnnouncementResponse.model_validate(a)
        resp.is_expired = a.is_expired()
        resp.is_visible = a.is_visible()
        response.append(resp)

    return response


@announcements_router.post("", response_model=AnnouncementResponse, status_code=status.HTTP_201_CREATED)
async def create_announcement(
    db: DbSession,
    current_user: User = Depends(RequireAdmin),
    audit: AuditServiceDep,
    notification: NotificationServiceDep,
    client_info: ClientInfo,
    announcement_data: AnnouncementCreate,
):
    """Create new announcement."""
    announcement = Announcement(
        author_id=current_user.id,
        title=announcement_data.title,
        content=announcement_data.content,
        attachment_path=announcement_data.attachment_path,
        target_audience=announcement_data.target_audience,
        specific_grade_number=announcement_data.specific_grade_number,
        is_important=announcement_data.is_important,
        is_pinned=announcement_data.is_pinned,
        expires_at=announcement_data.expires_at,
    )

    # Add specific classes
    if announcement_data.specific_class_ids:
        stmt = select(SchoolClass).where(SchoolClass.id.in_(announcement_data.specific_class_ids))
        result = await db.execute(stmt)
        classes = result.scalars().all()
        announcement.specific_classes = classes

    db.add(announcement)
    await db.flush()
    await db.refresh(announcement)

    # Send notifications
    # Get recipient IDs based on audience
    recipient_ids = await _get_announcement_recipients(db, announcement)
    if recipient_ids:
        await notification.notify_announcement(
            recipient_ids,
            announcement_data.title,
            announcement_data.content,
            announcement.id,
        )

    return AnnouncementResponse.model_validate(announcement)


@announcements_router.get("/{announcement_id}", response_model=AnnouncementResponse)
async def get_announcement(
    announcement_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get announcement by ID."""
    stmt = select(Announcement).where(Announcement.id == announcement_id)
    result = await db.execute(stmt)
    announcement = result.scalar_one_or_none()
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")

    resp = AnnouncementResponse.model_validate(announcement)
    resp.is_expired = announcement.is_expired()
    resp.is_visible = announcement.is_visible()
    return resp


@announcements_router.patch("/{announcement_id}", response_model=AnnouncementResponse)
async def update_announcement(
    announcement_id: UUID,
    db: DbSession,
    current_user: User = Depends(RequireAdmin),
    announcement_data: AnnouncementUpdate,
):
    """Update announcement."""
    stmt = select(Announcement).where(Announcement.id == announcement_id)
    result = await db.execute(stmt)
    announcement = result.scalar_one_or_none()
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")

    for field, value in announcement_data.model_dump(exclude_unset=True).items():
        if field == "specific_class_ids":
            if value is not None:
                stmt = select(SchoolClass).where(SchoolClass.id.in_(value))
                result = await db.execute(stmt)
                classes = result.scalars().all()
                announcement.specific_classes = classes
        else:
            setattr(announcement, field, value)

    await db.commit()
    await db.refresh(announcement)

    resp = AnnouncementResponse.model_validate(announcement)
    resp.is_expired = announcement.is_expired()
    resp.is_visible = announcement.is_visible()
    return resp


@announcements_router.delete("/{announcement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_announcement(
    announcement_id: UUID,
    db: DbSession,
    current_user: User = Depends(RequireAdmin),
):
    """Delete announcement."""
    stmt = select(Announcement).where(Announcement.id == announcement_id)
    result = await db.execute(stmt)
    announcement = result.scalar_one_or_none()
    if not announcement:
        raise HTTPException(status_code=404, detail="Announcement not found")

    await db.delete(announcement)
    await db.commit()


async def _get_announcement_recipients(db: AsyncSession, announcement: Announcement) -> List[UUID]:
    """Get user IDs for announcement based on audience."""
    from app.models import StudentClass

    if announcement.target_audience == AnnouncementAudienceEnum.ALL:
        stmt = select(User.id).where(User.is_active == True)
    elif announcement.target_audience == AnnouncementAudienceEnum.STUDENTS:
        stmt = select(User.id).where(User.role == RoleEnum.STUDENT, User.is_active == True)
    elif announcement.target_audience == AnnouncementAudienceEnum.TEACHERS:
        stmt = select(User.id).where(User.role == RoleEnum.TEACHER, User.is_active == True)
    elif announcement.target_audience == AnnouncementAudienceEnum.PARENTS:
        stmt = select(User.id).where(User.role == RoleEnum.PARENT, User.is_active == True)
    elif announcement.target_audience == AnnouncementAudienceEnum.STAFF:
        stmt = select(User.id).where(
            User.role.in_([RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER, RoleEnum.ACCOUNTANT]),
            User.is_active == True,
        )
    elif announcement.target_audience == AnnouncementAudienceEnum.SPECIFIC_CLASS:
        class_ids = [c.id for c in announcement.specific_classes]
        stmt = select(StudentClass.student_id).where(
            StudentClass.school_class_id.in_(class_ids),
            StudentClass.is_active == True,
        )
        # Also include parents of these students
        student_ids = [row[0] for row in (await db.execute(stmt)).all()]
        return student_ids  # Simplified - would need parent lookup
    elif announcement.target_audience == AnnouncementAudienceEnum.SPECIFIC_GRADE:
        stmt = select(StudentClass.student_id).join(SchoolClass).where(
            SchoolClass.grade_number == announcement.specific_grade_number,
            StudentClass.is_active == True,
        )
        student_ids = [row[0] for row in (await db.execute(stmt)).all()]
        return student_ids
    else:
        return []

    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


# ==================== MESSAGES ====================

messages_router = APIRouter(prefix="/messages", tags=["messages"])


@messages_router.get("", response_model=List[MessageResponse])
async def list_messages(
    db: DbSession,
    pagination: PaginationParams,
    current_user: CurrentUser,
    status_filter: Optional[MessageStatusEnum] = Query(None),
    sent: bool = Query(False),
):
    """List messages (received or sent)."""
    if sent:
        stmt = select(Message).where(Message.sender_id == current_user.id)
        if status_filter:
            stmt = stmt.where(Message.status == status_filter)
    else:
        stmt = select(Message).where(Message.recipient_id == current_user.id)
        if status_filter:
            stmt = stmt.where(Message.status == status_filter)
        # Exclude deleted by recipient
        stmt = stmt.where(Message.deleted_by_recipient == False)

    stmt = stmt.order_by(Message.created_at.desc())
    stmt = stmt.offset(pagination["offset"]).limit(pagination["limit"])
    result = await db.execute(stmt)
    messages = result.scalars().all()

    return [MessageResponse.model_validate(m) for m in messages]


@messages_router.post("", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def send_message(
    db: DbSession,
    current_user: CurrentUser,
    notification: NotificationServiceDep,
    message_data: MessageCreate,
):
    """Send message to another user."""
    # Verify recipient exists
    stmt = select(User).where(User.id == message_data.recipient_id, User.is_active == True)
    result = await db.execute(stmt)
    recipient = result.scalar_one_or_none()
    if not recipient:
        raise HTTPException(status_code=404, detail="Recipient not found")

    # Check permission to send
    if current_user.role == RoleEnum.STUDENT:
        # Students can only message their teachers
        if recipient.role not in [RoleEnum.TEACHER, RoleEnum.HEAD_TEACHER, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.DIRECTOR]:
            raise HTTPException(status_code=403, detail="Students can only message teachers")
    elif current_user.role == RoleEnum.TEACHER:
        # Teachers can message students in their classes, parents, admins
        if recipient.role == RoleEnum.STUDENT:
            # Check if student is in teacher's class
            from app.models import StudentClass, SchoolClass, TeacherSubject
            stmt = select(StudentClass.student_id).join(SchoolClass).join(
                TeacherSubject, TeacherSubject.classes.contains(SchoolClass)
            ).where(
                TeacherSubject.teacher_id == current_user.id,
                TeacherSubject.is_active == True,
            )
            result = await db.execute(stmt)
            teacher_student_ids = [row[0] for row in result.all()]
            if recipient.id not in teacher_student_ids:
                raise HTTPException(status_code=403, detail="Can only message your students")
        elif recipient.role not in [RoleEnum.PARENT, RoleEnum.DIRECTOR, RoleEnum.DEPUTY_DIRECTOR, RoleEnum.HEAD_TEACHER]:
            raise HTTPException(status_code=403, detail="Not allowed")
    elif current_user.role == RoleEnum.PARENT:
        # Parents can message their children's teachers
        if recipient.role != RoleEnum.TEACHER:
            raise HTTPException(status_code=403, detail="Parents can only message teachers")

    # Handle reply_to
    if message_data.reply_to_id:
        stmt = select(Message).where(Message.id == message_data.reply_to_id)
        result = await db.execute(stmt)
        reply_to = result.scalar_one_or_none()
        if not reply_to:
            raise HTTPException(status_code=404, detail="Reply-to message not found")
        if reply_to.recipient_id != current_user.id:
            raise HTTPException(status_code=403, detail="Not allowed")

    message = Message(
        sender_id=current_user.id,
        **message_data.model_dump(),
    )
    db.add(message)
    await db.flush()
    await db.refresh(message)

    # Notify recipient
    await notification.notify_new_message(
        message_data.recipient_id,
        current_user.full_name,
        message_data.subject,
        message.id,
    )

    return MessageResponse.model_validate(message)


@messages_router.get("/{message_id}", response_model=MessageResponse)
async def get_message(
    message_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get message by ID."""
    stmt = select(Message).where(Message.id == message_id)
    result = await db.execute(stmt)
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    # Check access
    if message.sender_id != current_user.id and message.recipient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    # Mark as read if recipient
    if message.recipient_id == current_user.id and message.status == MessageStatusEnum.UNREAD:
        message.mark_as_read()
        await db.commit()

    return MessageResponse.model_validate(message)


@messages_router.patch("/{message_id}", response_model=MessageResponse)
async def update_message(
    message_id: UUID,
    db: DbSession,
    current_user: CurrentUser,
    message_data: MessageUpdate,
):
    """Update message (mark read, delete)."""
    stmt = select(Message).where(Message.id == message_id)
    result = await db.execute(stmt)
    message = result.scalar_one_or_none()
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    # Check access
    if message.sender_id != current_user.id and message.recipient_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    for field, value in message_data.model_dump(exclude_unset=True).items():
        if field == "status" and value == MessageStatusEnum.READ:
            message.mark_as_read()
        elif field == "deleted_by_sender" and message.sender_id == current_user.id:
            message.deleted_by_sender = value
        elif field == "deleted_by_recipient" and message.recipient_id == current_user.id:
            message.deleted_by_recipient = value

    await db.commit()
    await db.refresh(message)
    return MessageResponse.model_validate(message)


# Include sub-routers
router.include_router(announcements_router)
router.include_router(messages_router)

from datetime import timezone