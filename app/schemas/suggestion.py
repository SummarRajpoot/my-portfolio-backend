from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field

class SuggestionBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    type: str = Field(..., pattern="^(course_topic|blog_topic|project_idea|general_feedback|bug_report)$")
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=20, max_length=2000)
    priority: str = Field("normal", pattern="^(low|normal|high)$")

class SuggestionCreate(SuggestionBase):
    pass

class SuggestionResponse(BaseModel):
    id: int
    name: str
    email: str
    type: str
    title: str
    description: str
    priority: str
    status: str
    admin_note: Optional[str] = None
    upvotes: int
    is_public: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SuggestionPublicResponse(BaseModel):
    id: int
    name: str
    email: str
    type: str
    title: str
    description: str
    priority: str
    status: str
    upvotes: int
    created_at: datetime

    class Config:
        from_attributes = True

class SuggestionUpdate(BaseModel):
    status: Optional[str] = Field(None, pattern="^(pending|reviewing|accepted|rejected|implemented)$")
    admin_note: Optional[str] = None
    is_public: Optional[bool] = None
    priority: Optional[str] = Field(None, pattern="^(low|normal|high)$")

class SuggestionListResponse(BaseModel):
    total: int
    suggestions: List[SuggestionResponse]
