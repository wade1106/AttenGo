"""Company models."""
from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import String, ForeignKey, DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class Company(Base):
    """Company (tenant) model."""

    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    line_channels: Mapped[List["CompanyLineChannel"]] = relationship(
        "CompanyLineChannel", back_populates="company", cascade="all, delete-orphan"
    )
    users: Mapped[List["User"]] = relationship(
        "User", back_populates="company", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Company(id={self.id}, name={self.name})>"


class CompanyLineChannel(Base):
    """LINE channel configuration for a company."""

    __tablename__ = "company_line_channels"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company_id: Mapped[int] = mapped_column(
        ForeignKey("companies.id", ondelete="CASCADE"), nullable=False
    )

    # LINE Bot configuration
    line_bot_user_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    channel_id: Mapped[str] = mapped_column(String(255), nullable=False)
    channel_secret: Mapped[str] = mapped_column(String(255), nullable=False)
    channel_access_token: Mapped[str] = mapped_column(Text, nullable=False)
    liff_id: Mapped[str] = mapped_column(String(255), nullable=True)

    # Metadata
    is_active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    company: Mapped["Company"] = relationship("Company", back_populates="line_channels")

    def __repr__(self) -> str:
        return f"<CompanyLineChannel(id={self.id}, company_id={self.company_id})>"
