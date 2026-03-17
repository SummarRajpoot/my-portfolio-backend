from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.blog import BlogPost
from app.models.contact import ContactMessage
from app.models.project import Project
from app.models.testimonial import Testimonial
from app.routers.auth import get_current_admin

router = APIRouter()


@router.get("/stats")
@router.get("/dashboard")
async def get_admin_stats(
    current_admin: str = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    # Overview queries
    total_messages = db.query(func.count(ContactMessage.id)).scalar() or 0
    unread_messages = db.query(func.count(ContactMessage.id)).filter(ContactMessage.is_read.is_(False)).scalar() or 0

    total_projects = db.query(func.count(Project.id)).scalar() or 0
    published_projects = db.query(func.count(Project.id)).filter(Project.published.is_(True)).scalar() or 0

    total_blog_posts = db.query(func.count(BlogPost.id)).scalar() or 0
    published_posts = db.query(func.count(BlogPost.id)).filter(BlogPost.published.is_(True)).scalar() or 0

    total_testimonials = db.query(func.count(Testimonial.id)).scalar() or 0
    pending_testimonials = db.query(func.count(Testimonial.id)).filter(Testimonial.approved.is_(False)).scalar() or 0

    # Recent Messages
    recent_messages_qs = (
        db.query(ContactMessage).order_by(ContactMessage.created_at.desc()).limit(5).all()
    )
    recent_messages = [
        {
            "id": m.id,
            "name": f"{m.first_name} {m.last_name}".strip(),
            "email": m.email,
            "subject": m.subject,
            "date": m.created_at,
            "is_read": m.is_read,
        }
        for m in recent_messages_qs
    ]

    # Top Blog Posts
    top_blog_posts_qs = (
        db.query(BlogPost).filter(BlogPost.published.is_(True)).order_by(BlogPost.views.desc()).limit(5).all()
    )
    
    max_views = 0
    if top_blog_posts_qs and top_blog_posts_qs[0].views > 0:
        max_views = top_blog_posts_qs[0].views

    top_blog_posts = [
        {
            "id": p.id,
            "title": p.title,
            "views": p.views,
            "progress": (p.views / max_views * 100) if max_views > 0 else 0,
        }
        for p in top_blog_posts_qs
    ]

    # Monthly Messages (last 6 months)
    messages_qs = db.query(ContactMessage.created_at).all()
    months_map = {}
    now = datetime.utcnow()
    for m in messages_qs:
        dt = m[0]
        # Only consider last 6 months roughly
        if (now - dt).days <= 180:
            month_key = dt.strftime("%Y-%m")
            month_label = dt.strftime("%b")
            if month_key not in months_map:
                months_map[month_key] = {"month": month_label, "count": 0, "sort": dt.strftime("%Y%m")}
            months_map[month_key]["count"] += 1
    
    # Fill missing months for the last 6 months
    for i in range(5, -1, -1):
        # Rough month subtraction using days to avoid external dependencies
        dt_month = now.month - i
        dt_year = now.year
        if dt_month <= 0:
            dt_month += 12
            dt_year -= 1
        
        # Format strings manually
        month_key = f"{dt_year}-{dt_month:02d}"
        
        # Get abbreviated month name (Jan, Feb, etc.)
        from calendar import month_abbr
        month_label = month_abbr[dt_month]
        
        if month_key not in months_map:
            months_map[month_key] = {"month": month_label, "count": 0, "sort": f"{dt_year}{dt_month:02d}"}

    monthly_messages = sorted(list(months_map.values()), key=lambda x: x["sort"])
    # remove sort key
    monthly_messages = [{"month": x["month"], "count": x["count"]} for x in monthly_messages]


    return {
        "overview": {
            "total_messages": total_messages,
            "unread_messages": unread_messages,
            "total_projects": total_projects,
            "published_projects": published_projects,
            "total_blog_posts": total_blog_posts,
            "published_posts": published_posts,
            "total_testimonials": total_testimonials,
            "pending_testimonials": pending_testimonials,
        },
        "recent_messages": recent_messages,
        "top_blog_posts": top_blog_posts,
        "monthly_messages": monthly_messages,
    }
