from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.contact import ContactMessage
from app.schemas.contact import ContactCreate, ContactListResponse, ContactResponse
from app.services.email_service import send_confirmation_email, send_contact_notification
from app.utils.helpers import get_client_ip
from app.routers.auth import get_current_admin
import logging


router = APIRouter()
logger = logging.getLogger(__name__)


@router.post(
    "/send",
    status_code=status.HTTP_201_CREATED,
)
async def send_contact_message(
    contact: ContactCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> dict:
    client_ip: str = get_client_ip(request)

    new_message = ContactMessage(
        first_name=contact.first_name,
        last_name=contact.last_name,
        email=contact.email,
        phone=contact.phone,
        subject=contact.subject,
        budget_range=contact.budget_range,
        message=contact.message,
        ip_address=client_ip,
    )

    try:
        db.add(new_message)
        db.commit()
        db.refresh(new_message)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to save contact message: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save your message. Please try again later.",
        ) from exc

    # Fire-and-forget email sending using background tasks
    background_tasks.add_task(
        send_contact_notification,
        new_message.first_name,
        new_message.last_name,
        new_message.email,
        new_message.phone,
        new_message.subject,
        new_message.budget_range,
        new_message.message,
        new_message.ip_address,
    )
    background_tasks.add_task(
        send_confirmation_email,
        new_message.email,
        new_message.first_name,
    )

    logger.info("Contact message stored with id=%s from ip=%s", new_message.id, client_ip)

    return {
        "success": True,
        "message": "Your message has been sent! I will respond within 24 hours.",
        "id": new_message.id,
    }


@router.get(
    "/messages",
    response_model=ContactListResponse,
)
async def list_contact_messages(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    is_read: Optional[bool] = Query(default=None),
    search: Optional[str] = Query(default=None),
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ContactListResponse:
    query = select(ContactMessage)

    if is_read is not None:
        query = query.where(ContactMessage.is_read.is_(is_read))

    if search:
        like_pattern = f"%{search}%"
        query = query.where(
            or_(
                ContactMessage.email.ilike(like_pattern),
                ContactMessage.first_name.ilike(like_pattern),
                ContactMessage.last_name.ilike(like_pattern),
                ContactMessage.subject.ilike(like_pattern),
            ),
        )

    query = query.order_by(ContactMessage.created_at.desc()).offset(skip).limit(limit)

    try:
        messages = db.scalars(query).all()
        count_query = select(func.count()).select_from(ContactMessage)
        if is_read is not None or search:
            # Apply same filters to count query
            if is_read is not None:
                count_query = count_query.where(ContactMessage.is_read.is_(is_read))
            if search:
                like_pattern = f"%{search}%"
                count_query = count_query.where(
                    or_(
                        ContactMessage.email.ilike(like_pattern),
                        ContactMessage.first_name.ilike(like_pattern),
                        ContactMessage.last_name.ilike(like_pattern),
                        ContactMessage.subject.ilike(like_pattern),
                    ),
                )
        total = db.scalar(count_query) or 0
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch contact messages: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch contact messages.",
        ) from exc

    return ContactListResponse(
        total=total,
        messages=[ContactResponse.model_validate(m) for m in messages],
    )


@router.patch(
    "/messages/{message_id}/read",
    response_model=ContactResponse,
)
async def mark_message_read(
    message_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ContactResponse:
    try:
        message = db.get(ContactMessage, message_id)
        if message is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        message.is_read = True
        db.add(message)
        db.commit()
        db.refresh(message)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to mark message as read: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update message.",
        ) from exc

    return ContactResponse.model_validate(message)


@router.patch(
    "/messages/{message_id}/replied",
    response_model=ContactResponse,
)
async def mark_message_replied(
    message_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ContactResponse:
    try:
        message = db.get(ContactMessage, message_id)
        if message is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        message.is_replied = True
        db.add(message)
        db.commit()
        db.refresh(message)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to mark message as replied: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update message.",
        ) from exc

    return ContactResponse.model_validate(message)


@router.delete(
    "/messages/{message_id}",
    status_code=status.HTTP_200_OK,
)
async def delete_message(
    message_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    try:
        message = db.get(ContactMessage, message_id)
        if message is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        db.delete(message)
        db.commit()
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to delete message: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete message.",
        ) from exc

    return {"success": True, "message": "Deleted"}

