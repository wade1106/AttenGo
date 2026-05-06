"""Company repository."""
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models.company import Company, CompanyLineChannel


class CompanyRepository:
    """Company data access."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, company_id: int) -> Optional[Company]:
        """Get company by ID."""
        return self.db.query(Company).filter(Company.id == company_id).first()

    def get_channel_by_bot_user_id(self, bot_user_id: str) -> Optional[CompanyLineChannel]:
        """Get LINE channel by bot user ID (destination)."""
        return self.db.query(CompanyLineChannel).filter(
            CompanyLineChannel.line_bot_user_id == bot_user_id,
            CompanyLineChannel.is_active == True
        ).first()

    def get_channel_by_company_id(self, company_id: int) -> Optional[CompanyLineChannel]:
        """Get LINE channel by company ID."""
        return self.db.query(CompanyLineChannel).filter(
            CompanyLineChannel.company_id == company_id,
            CompanyLineChannel.is_active == True
        ).first()

    def create(self, company: Company) -> Company:
        """Create new company."""
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def create_channel(self, channel: CompanyLineChannel) -> CompanyLineChannel:
        """Create new LINE channel."""
        self.db.add(channel)
        self.db.commit()
        self.db.refresh(channel)
        return channel

    def list_companies(self, skip: int = 0, limit: int = 100) -> List[Company]:
        """List all companies."""
        return self.db.query(Company).offset(skip).limit(limit).all()
