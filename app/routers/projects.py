from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from app.routers.auth import get_current_admin
import logging


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    category: Optional[str] = Query(default=None),
    featured: Optional[bool] = Query(default=None),
    published: Optional[bool] = Query(default=True),
    db: Session = Depends(get_db),
) -> List[ProjectResponse]:
    query = db.query(Project)

    if category:
        query = query.filter(Project.category == category)
    if featured is not None:
        query = query.filter(Project.featured.is_(featured))
    if published is not None:
        query = query.filter(Project.published.is_(published))

    try:
        projects: List[Project] = (
            query.order_by(desc(Project.featured), asc(Project.order_index), desc(Project.created_at)).all()
        )
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch projects: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch projects.",
        ) from exc

    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> ProjectResponse:
    project: Optional[Project] = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ProjectResponse.model_validate(project)


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_project(
    payload: ProjectCreate,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    data = payload.model_dump()
    project = Project(
        title=data["title"],
        description=data["description"],
        tech_stack=data["tech_stack"],
        category=data.get("category"),
        featured=data.get("featured", False),
        live_url=data.get("live_url"),
        github_url=data.get("github_url"),
        image_url=data.get("image_url"),
        thumbnail_gradient=data.get("thumbnail_gradient"),
        stats_users=data.get("stats_users"),
        stats_rating=data.get("stats_rating"),
        stats_duration=data.get("stats_duration"),
        order_index=data.get("order_index", 0),
        published=data.get("published", True),
    )

    try:
        db.add(project)
        db.commit()
        db.refresh(project)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to create project: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project.",
        ) from exc

    return ProjectResponse.model_validate(project)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> ProjectResponse:
    project: Optional[Project] = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project, field, value)

    try:
        db.add(project)
        db.commit()
        db.refresh(project)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to update project: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update project.",
        ) from exc

    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}")
async def delete_project(
    project_id: int,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    project: Optional[Project] = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    try:
        db.delete(project)
        db.commit()
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to delete project: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete project.",
        ) from exc

    return {"success": True}


@router.get("/featured/list", response_model=List[ProjectResponse])
async def get_featured_projects(
    db: Session = Depends(get_db),
) -> List[ProjectResponse]:
    try:
        projects: List[Project] = (
            db.query(Project)
            .filter(Project.featured.is_(True), Project.published.is_(True))
            .order_by(asc(Project.order_index))
            .limit(6)
            .all()
        )
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch featured projects: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch featured projects.",
        ) from exc

    return [ProjectResponse.model_validate(p) for p in projects]

