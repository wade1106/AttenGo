"""Company schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class CompanyBase(BaseModel):
    """Base company schema."""
    name: str
    description: Optional[str] = None


class CompanyCreate(CompanyBase):
    """Create company schema."""
    pass


class CompanyUpdate(BaseModel):
    """Update company schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CompanyResponse(CompanyBase):
    """Company response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CompanyLineChannelBase(BaseModel):
    """Base LINE channel schema."""
    line_bot_user_id: str
    channel_id: str
    channel_secret: str
    channel_access_token: str
    liff_id: Optional[str] = None


class CompanyLineChannelCreate(CompanyLineChannelBase):
    """Create LINE channel schema."""
    company_id: int


class CompanyLineChannelUpdate(BaseModel):
    """Update LINE channel schema."""
    channel_secret: Optional[str] = None
    channel_access_token: Optional[str] = None
    liff_id: Optional[str] = None
    is_active: Optional[bool] = None


class CompanyLineChannelResponse(CompanyLineChannelBase):
    """LINE channel response schema."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
