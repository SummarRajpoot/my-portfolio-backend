from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class BlogPostCreate(BaseModel):
    title: str = Field(min_length=5, max_length=300)
    slug: Optional[str] = Field(default=None, min_length=3, max_length=300)
    excerpt: str = Field(min_length=20, max_length=500)
    content: str = Field(min_length=100)
    category: str
    tags: List[str] = Field(default_factory=list)
    thumbnail_gradient: Optional[str] = None
    cover_image: Optional[str] = None
    featured: bool = False
    published: bool = False
    read_time: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None


class BlogPostUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=5, max_length=300)
    slug: Optional[str] = Field(default=None, min_length=3, max_length=300)
    excerpt: Optional[str] = Field(default=None, min_length=20, max_length=500)
    content: Optional[str] = Field(default=None, min_length=100)
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    thumbnail_gradient: Optional[str] = None
    cover_image: Optional[str] = None
    featured: Optional[bool] = None
    published: Optional[bool] = None
    read_time: Optional[str] = None
    meta_title: Optional[str] = None
    meta_description: Optional[str] = None


class BlogPostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    slug: str
    excerpt: str
    content: str
    category: str
    tags: List[str]
    thumbnail_gradient: Optional[str]
    cover_image: Optional[str]
    featured: bool
    published: bool
    views: int
    likes: int
    read_time: Optional[str]
    meta_title: Optional[str]
    meta_description: Optional[str]
    created_at: datetime
    updated_at: datetime


class BlogListResponse(BaseModel):
    total: int
    posts: List[BlogPostResponse]

