from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ProjectCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=20)
    tech_stack: List[str]
    category: str
    featured: bool = False
    live_url: Optional[str] = None
    github_url: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_gradient: Optional[str] = None
    stats_users: Optional[str] = None
    stats_rating: Optional[str] = None
    stats_duration: Optional[str] = None
    order_index: int = 0
    published: bool = True


class ProjectUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    description: Optional[str] = Field(default=None, min_length=20)
    tech_stack: Optional[List[str]] = None
    category: Optional[str] = None
    featured: Optional[bool] = None
    live_url: Optional[str] = None
    github_url: Optional[str] = None
    image_url: Optional[str] = None
    thumbnail_gradient: Optional[str] = None
    stats_users: Optional[str] = None
    stats_rating: Optional[str] = None
    stats_duration: Optional[str] = None
    order_index: Optional[int] = None
    published: Optional[bool] = None


class ProjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    tech_stack: List[str]
    category: Optional[str]
    featured: bool
    live_url: Optional[str]
    github_url: Optional[str]
    image_url: Optional[str]
    thumbnail_gradient: Optional[str]
    stats_users: Optional[str]
    stats_rating: Optional[str]
    stats_duration: Optional[str]
    order_index: int
    published: bool
    created_at: datetime

