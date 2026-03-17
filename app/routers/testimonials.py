from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.testimonial import Testimonial
from app.schemas.testimonial import (
    TestimonialCreate,
    TestimonialResponse,
    TestimonialUpdate,
)
from app.routers.auth import get_current_admin
import logging


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=List[TestimonialResponse])
async def list_testimonials(
    type: Optional[str] = Query(default=None),  # noqa: A002
    approved: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> List[TestimonialResponse]:
    query = db.query(Testimonial)

    if approved:
        query = query.filter(Testimonial.approved.is_(True))
    if type:
        query = query.filter(Testimonial.type == type)

    try:
        testimonials: List[Testimonial] = (
            query.order_by(asc(Testimonial.order_index), desc(Testimonial.created_at)).all()
        )
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch testimonials: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch testimonials.",
        ) from exc

    return [TestimonialResponse.model_validate(t) for t in testimonials]


@router.get("/all")
async def list_all_testimonials(
    db: Session = Depends(get_db),
) -> dict:
    try:
        testimonials: List[Testimonial] = (
            db.query(Testimonial)
            .order_by(asc(Testimonial.order_index), desc(Testimonial.created_at))
            .all()
        )
        total = db.query(func.count(Testimonial.id)).scalar() or 0
        approved_count = db.query(func.count(Testimonial.id)).filter(Testimonial.approved.is_(True)).scalar() or 0
        pending_count = total - approved_count
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch all testimonials: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch testimonials.",
        ) from exc

    return {
        "total": total,
        "approved": approved_count,
        "pending": pending_count,
        "testimonials": [TestimonialResponse.model_validate(t) for t in testimonials],
    }


@router.post(
    "",
    response_model=TestimonialResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_testimonial(
    payload: TestimonialCreate,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> TestimonialResponse:
    data = payload.model_dump()
    testimonial = Testimonial(
        name=data["name"],
        role=data.get("role"),
        company=data.get("company"),
        country=data.get("country"),
        flag=data.get("flag"),
        message=data["message"],
        rating=data.get("rating", 5),
        avatar_initials=data.get("avatar_initials"),
        avatar_gradient=data.get("avatar_gradient"),
        type=data.get("type", "client"),
        project=data.get("project"),
        approved=False,
    )

    try:
        db.add(testimonial)
        db.commit()
        db.refresh(testimonial)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to create testimonial: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create testimonial.",
        ) from exc

    return TestimonialResponse.model_validate(testimonial)


@router.patch("/{testimonial_id}/approve", response_model=TestimonialResponse)
async def approve_testimonial(
    testimonial_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> TestimonialResponse:
    testimonial: Optional[Testimonial] = db.get(Testimonial, testimonial_id)
    if testimonial is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Testimonial not found")

    testimonial.approved = True

    try:
        db.add(testimonial)
        db.commit()
        db.refresh(testimonial)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to approve testimonial: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update testimonial.",
        ) from exc

    return TestimonialResponse.model_validate(testimonial)


@router.patch("/{testimonial_id}/reject", response_model=TestimonialResponse)
async def reject_testimonial(
    testimonial_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> TestimonialResponse:
    testimonial: Optional[Testimonial] = db.get(Testimonial, testimonial_id)
    if testimonial is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Testimonial not found")

    testimonial.approved = False

    try:
        db.add(testimonial)
        db.commit()
        db.refresh(testimonial)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to reject testimonial: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update testimonial.",
        ) from exc

    return TestimonialResponse.model_validate(testimonial)


@router.delete("/{testimonial_id}")
async def delete_testimonial(
    testimonial_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    testimonial: Optional[Testimonial] = db.get(Testimonial, testimonial_id)
    if testimonial is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Testimonial not found")

    try:
        db.delete(testimonial)
        db.commit()
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to delete testimonial: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete testimonial.",
        ) from exc

    return {"success": True}

