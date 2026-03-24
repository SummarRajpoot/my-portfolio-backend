from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.blog import BlogPost
from app.schemas.blog import (
    BlogListResponse,
    BlogPostCreate,
    BlogPostResponse,
    BlogPostUpdate,
)
from app.utils.helpers import calculate_read_time, slugify
from app.routers.auth import get_current_admin
import logging


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/posts", response_model=BlogListResponse)
async def list_blog_posts(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    category: Optional[str] = Query(default=None),
    featured: Optional[bool] = Query(default=None),
    published: Optional[bool] = Query(default=True),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
) -> BlogListResponse:
    query = db.query(BlogPost)

    if category:
        query = query.filter(BlogPost.category == category)
    if featured is not None:
        query = query.filter(BlogPost.featured.is_(featured))
    if published is not None:
        query = query.filter(BlogPost.published.is_(published))
    if search:
        like_pattern = f"%{search}%"
        query = query.filter(
            BlogPost.title.ilike(like_pattern) | BlogPost.excerpt.ilike(like_pattern),
        )

    try:
        total = query.count()
        posts: List[BlogPost] = (
            query.order_by(desc(BlogPost.created_at)).offset(skip).limit(limit).all()
        )
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch blog posts: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch posts.",
        ) from exc

    return BlogListResponse(
        total=total,
        posts=[BlogPostResponse.model_validate(post) for post in posts],
    )


@router.get("/posts/{slug}", response_model=BlogPostResponse)
async def get_blog_post(
    slug: str,
    db: Session = Depends(get_db),
) -> BlogPostResponse:
    post: Optional[BlogPost] = db.query(BlogPost).filter(BlogPost.slug == slug).first()
    if post is None or not post.published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    try:
        post.views += 1
        db.add(post)
        db.commit()
        db.refresh(post)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to increment blog post views: %s", exc, exc_info=True)

    return BlogPostResponse.model_validate(post)


def _generate_unique_slug(db: Session, base_slug: str) -> str:
    slug_candidate = base_slug
    counter = 2
    while db.query(BlogPost).filter(BlogPost.slug == slug_candidate).first() is not None:
        slug_candidate = f"{base_slug}-{counter}"
        counter += 1
    return slug_candidate


@router.post(
    "/posts",
    response_model=BlogPostResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_blog_post(
    payload: BlogPostCreate,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> BlogPostResponse:
    data = payload.model_dump()

    raw_slug = data.get("slug") or slugify(data["title"])
    unique_slug = _generate_unique_slug(db, raw_slug)

    read_time = calculate_read_time(data["content"])

    new_post = BlogPost(
        title=data["title"],
        slug=unique_slug,
        excerpt=data["excerpt"],
        content=data["content"],
        category=data["category"],
        tags=data["tags"],
        thumbnail_gradient=data.get("thumbnail_gradient"),
        cover_image=data.get("cover_image"),
        featured=data.get("featured", False),
        published=data.get("published", False),
        read_time=read_time,
        meta_title=data.get("meta_title"),
        meta_description=data.get("meta_description"),
    )

    try:
        db.add(new_post)
        db.commit()
        db.refresh(new_post)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to create blog post: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create post.",
        ) from exc

    return BlogPostResponse.model_validate(new_post)


@router.put("/posts/{slug}", response_model=BlogPostResponse)
async def update_blog_post(
    slug: str,
    payload: BlogPostUpdate,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> BlogPostResponse:
    post: Optional[BlogPost] = db.query(BlogPost).filter(BlogPost.slug == slug).first()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    update_data = payload.model_dump(exclude_unset=True)
    title_changed = "title" in update_data
    content_changed = "content" in update_data

    for field, value in update_data.items():
        setattr(post, field, value)

    if title_changed and "slug" not in update_data:
        base_slug = slugify(post.title)
        post.slug = _generate_unique_slug(db, base_slug)

    if content_changed:
        post.read_time = calculate_read_time(post.content)

    try:
        db.add(post)
        db.commit()
        db.refresh(post)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to update blog post: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update post.",
        ) from exc

    return BlogPostResponse.model_validate(post)


@router.delete("/posts/{slug}")
async def delete_blog_post(
    slug: str,
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> dict:
    post: Optional[BlogPost] = db.query(BlogPost).filter(BlogPost.slug == slug).first()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    try:
        db.delete(post)
        db.commit()
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to delete blog post: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete post.",
        ) from exc

    return {"success": True, "message": "Post deleted"}


@router.post("/posts/{slug}/like")
async def like_blog_post(
    slug: str,
    db: Session = Depends(get_db),
) -> dict:
    post: Optional[BlogPost] = db.query(BlogPost).filter(BlogPost.slug == slug).first()
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")

    try:
        post.likes += 1
        db.add(post)
        db.commit()
        db.refresh(post)
    except SQLAlchemyError as exc:  # noqa: BLE001
        db.rollback()
        logger.error("Failed to like blog post: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to like post.",
        ) from exc

    return {"slug": slug, "likes": post.likes}


@router.get("/categories")
async def list_categories(
    db: Session = Depends(get_db),
) -> List[dict]:
    try:
        rows = (
            db.query(BlogPost.category, func.count(BlogPost.id))
            .filter(BlogPost.published.is_(True))
            .group_by(BlogPost.category)
            .order_by(func.count(BlogPost.id).desc())
            .all()
        )
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch blog categories: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch categories.",
        ) from exc

    return [{"category": category, "count": count} for category, count in rows]


@router.get("/featured", response_model=BlogListResponse)
async def get_featured_posts(
    db: Session = Depends(get_db),
) -> BlogListResponse:
    try:
        query = (
            db.query(BlogPost)
            .filter(BlogPost.published.is_(True), BlogPost.featured.is_(True))
            .order_by(desc(BlogPost.created_at))
        )
        total = query.count()
        posts: List[BlogPost] = query.limit(3).all()
    except SQLAlchemyError as exc:  # noqa: BLE001
        logger.error("Failed to fetch featured posts: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch featured posts.",
        ) from exc

    return BlogListResponse(
        total=total,
        posts=[BlogPostResponse.model_validate(post) for post in posts],
    )

