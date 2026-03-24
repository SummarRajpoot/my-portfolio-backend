from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.suggestion import Suggestion
from app.schemas.suggestion import (
    SuggestionCreate,
    SuggestionResponse,
    SuggestionPublicResponse,
    SuggestionUpdate,
    SuggestionListResponse,
)
from app.services.email_service import send_suggestion_notification, send_suggestion_confirmation
from app.utils.helpers import get_client_ip
from app.routers.auth import get_current_admin

router = APIRouter()

@router.post("/", response_model=SuggestionPublicResponse, status_code=status.HTTP_201_CREATED)
async def create_suggestion(
    request: Request,
    suggestion_in: SuggestionCreate,
    db: Session = Depends(get_db)
):
    """Public endpoint to submit a suggestion."""
    client_ip = get_client_ip(request)
    
    db_suggestion = Suggestion(
        **suggestion_in.model_dump(),
        ip_address=client_ip
    )
    db.add(db_suggestion)
    db.commit()
    db.refresh(db_suggestion)
    
    # Send notifications
    await send_suggestion_notification(
        name=db_suggestion.name,
        email=db_suggestion.email,
        type=db_suggestion.type,
        title=db_suggestion.title,
        description=db_suggestion.description,
        priority=db_suggestion.priority
    )
    
    await send_suggestion_confirmation(
        email=db_suggestion.email,
        name=db_suggestion.name,
        title=db_suggestion.title
    )
    
    return db_suggestion

@router.get("/public", response_model=List[SuggestionPublicResponse])
async def get_public_suggestions(
    type: Optional[str] = None,
    status: Optional[str] = None,
    sort: str = "newest",
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Public endpoint to show public suggestions."""
    query = db.query(Suggestion).filter(Suggestion.is_public == True)
    
    if type:
        query = query.filter(Suggestion.type == type)
    if status:
        query = query.filter(Suggestion.status == status)
        
    if sort == "newest":
        query = query.order_by(desc(Suggestion.created_at))
    else:
        query = query.order_by(desc(Suggestion.upvotes), desc(Suggestion.created_at))
        
    suggestions = query.offset(skip).limit(limit).all()
    return suggestions

@router.post("/{id}/toggle-upvote")
async def toggle_upvote_suggestion(id: int, action: str = "like", db: Session = Depends(get_db)):
    """Public endpoint to toggle upvote on a suggestion."""
    suggestion = db.query(Suggestion).filter(Suggestion.id == id).first()
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
        
    if action == "like":
        suggestion.upvotes += 1
    elif action == "unlike" and suggestion.upvotes > 0:
        suggestion.upvotes -= 1
        
    db.commit()
    db.refresh(suggestion)
    
    return {"id": id, "upvotes": suggestion.upvotes}

@router.get("/", response_model=SuggestionListResponse)
async def get_all_suggestions(
    type: Optional[str] = None,
    status: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    search: Optional[str] = None,
    db: Session = Depends(get_db),
    current_admin: str = Depends(get_current_admin)
):
    """Admin endpoint to list all suggestions."""
    query = db.query(Suggestion)
    
    if type:
        query = query.filter(Suggestion.type == type)
    if status:
        query = query.filter(Suggestion.status == status)
    if search:
        query = query.filter(
            (Suggestion.title.ilike(f"%{search}%")) | 
            (Suggestion.description.ilike(f"%{search}%")) |
            (Suggestion.name.ilike(f"%{search}%")) |
            (Suggestion.email.ilike(f"%{search}%"))
        )
        
    total = query.count()
    suggestions = query.order_by(desc(Suggestion.created_at)).offset(skip).limit(limit).all()
    
    return {"total": total, "suggestions": suggestions}

@router.patch("/{id}", response_model=SuggestionResponse)
async def update_suggestion(
    id: int,
    suggestion_update: SuggestionUpdate,
    db: Session = Depends(get_db),
    current_admin: str = Depends(get_current_admin)
):
    """Admin endpoint to update a suggestion."""
    db_suggestion = db.query(Suggestion).filter(Suggestion.id == id).first()
    if not db_suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
        
    update_data = suggestion_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_suggestion, key, value)
        
    db.commit()
    db.refresh(db_suggestion)
    return db_suggestion

@router.delete("/{id}")
async def delete_suggestion(
    id: int,
    db: Session = Depends(get_db),
    current_admin: str = Depends(get_current_admin)
):
    """Admin endpoint to delete a suggestion."""
    db_suggestion = db.query(Suggestion).filter(Suggestion.id == id).first()
    if not db_suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")
        
    db.delete(db_suggestion)
    db.commit()
    return {"success": True}

@router.get("/stats")
async def get_suggestion_stats(
    db: Session = Depends(get_db),
    current_admin: str = Depends(get_current_admin)
):
    """Admin endpoint to get suggestion statistics."""
    total = db.query(Suggestion).count()
    
    by_type = dict(db.query(Suggestion.type, func.count(Suggestion.id)).group_by(Suggestion.type).all())
    by_status = dict(db.query(Suggestion.status, func.count(Suggestion.id)).group_by(Suggestion.status).all())
    
    # Fill in zeros for missing keys
    all_types = ["course_topic", "blog_topic", "project_idea", "general_feedback", "bug_report"]
    all_statuses = ["pending", "reviewing", "accepted", "rejected", "implemented"]
    
    type_stats = {t: by_type.get(t, 0) for t in all_types}
    status_stats = {s: by_status.get(s, 0) for s in all_statuses}
    
    recent = db.query(Suggestion).order_by(desc(Suggestion.created_at)).limit(5).all()
    
    return {
        "total": total,
        "by_type": type_stats,
        "by_status": status_stats,
        "recent": [SuggestionResponse.model_validate(r) for r in recent]
    }
