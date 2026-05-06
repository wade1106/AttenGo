"""User schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.user import UserRole


class UserBase(BaseModel):
    """Base user schema."""
    name: str
    email: Optional[str] = None
    role: UserRole = UserRole.EMPLOYEE
    department: Optional[str] = None
    title: Optional[str] = None


class UserCreate(UserBase):
    """Create user schema."""
    company_id: Optional[int] = None  # 由 API 端點從 JWT 注入，前端不需傳送
    line_user_id: Optional[str] = None
    password: Optional[str] = None


class UserUpdate(BaseModel):
    """Update user schema."""
    name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[UserRole] = None
    department: Optional[str] = None
    title: Optional[str] = None
    line_user_id: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(UserBase):
    """User response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    line_user_id: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class UserLogin(BaseModel):
    """User login schema."""
    email: str
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
