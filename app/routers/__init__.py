from fastapi import APIRouter

from app.routers import blog, contact, projects, testimonials, auth, admin, suggestions

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
api_router.include_router(contact.router, prefix="/contact", tags=["Contact"])
api_router.include_router(blog.router, prefix="/blog", tags=["Blog"])
api_router.include_router(projects.router, prefix="/projects", tags=["Projects"])
api_router.include_router(testimonials.router, prefix="/testimonials", tags=["Testimonials"])
api_router.include_router(suggestions.router, prefix="/suggestions", tags=["Suggestions"])

__all__ = ["auth", "admin", "contact", "blog", "projects", "testimonials", "suggestions", "api_router"]

