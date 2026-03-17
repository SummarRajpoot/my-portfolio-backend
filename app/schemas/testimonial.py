from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TestimonialCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    role: Optional[str] = None
    company: Optional[str] = None
    country: Optional[str] = None
    flag: Optional[str] = None
    message: str = Field(min_length=20, max_length=1000)
    rating: int = Field(default=5, ge=1, le=5)
    avatar_initials: Optional[str] = None
    avatar_gradient: Optional[str] = None
    type: str = "client"
    project: Optional[str] = None


class TestimonialUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    role: Optional[str] = None
    company: Optional[str] = None
    country: Optional[str] = None
    flag: Optional[str] = None
    message: Optional[str] = Field(default=None, min_length=20, max_length=1000)
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    avatar_initials: Optional[str] = None
    avatar_gradient: Optional[str] = None
    type: Optional[str] = None
    project: Optional[str] = None


class TestimonialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: Optional[str]
    company: Optional[str]
    country: Optional[str]
    flag: Optional[str]
    message: str
    rating: int
    avatar_initials: Optional[str]
    avatar_gradient: Optional[str]
    type: str
    project: Optional[str]
    approved: bool
    created_at: datetime

