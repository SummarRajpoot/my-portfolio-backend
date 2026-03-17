from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ContactCreate(BaseModel):
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=20)
    subject: str = Field(min_length=5, max_length=200)
    budget_range: Optional[str] = None
    message: str = Field(min_length=20, max_length=2000)


class ContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    subject: str
    message: str
    is_read: bool
    is_replied: bool
    created_at: datetime


class ContactListResponse(BaseModel):
    total: int
    messages: List[ContactResponse]

