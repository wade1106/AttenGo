"""API dependencies."""
from typing import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.config import get_settings
from app.services.auth_service import AuthService

security = HTTPBearer()


def get_db_session() -> Generator[Session, None, None]:
    """Get database session."""
    yield from get_db()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db_session),
):
    """Get current authenticated user from JWT token."""
    token = credentials.credentials
    auth_service = AuthService(db)
    user = auth_service.verify_token(token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )
    return user
