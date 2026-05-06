"""User repository."""
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models.user import User, UserRole


class UserRepository:
    """User data access."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.db.query(User).filter(User.id == user_id).first()

    def get_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.db.query(User).filter(User.email == email).first()

    def get_by_line_user_id(self, company_id: int, line_user_id: str) -> Optional[User]:
        """Get user by LINE User ID within a company."""
        return self.db.query(User).filter(
            User.company_id == company_id,
            User.line_user_id == line_user_id
        ).first()

    def list_by_company(self, company_id: int, skip: int = 0, limit: int = 100) -> List[User]:
        """List users by company."""
        return self.db.query(User).filter(
            User.company_id == company_id
        ).offset(skip).limit(limit).all()

    def create(self, user: User) -> User:
        """Create new user."""
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User) -> User:
        """Update user."""
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        """Delete user."""
        self.db.delete(user)
        self.db.commit()