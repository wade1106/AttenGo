"""Employee management endpoints."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db_session, get_current_user
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

router = APIRouter()


@router.get("", response_model=List[UserResponse])
def list_employees(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """List all employees in the company."""
    user_repo = UserRepository(db)
    users = user_repo.list_by_company(current_user.company_id)

    # Manager only sees own department
    if current_user.role == UserRole.MANAGER and current_user.department:
        users = [u for u in users if u.department == current_user.department]

    return users


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: UserCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Create a new employee (admin only)."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理員權限")

    user_repo = UserRepository(db)

    # Check email uniqueness within company
    if payload.email:
        existing = user_repo.get_by_email(payload.email)
        if existing and existing.company_id == current_user.company_id:
            raise HTTPException(status_code=400, detail="此 Email 已被使用")

    auth_service = AuthService(db)
    new_user = User(
        company_id=current_user.company_id,
        name=payload.name,
        email=payload.email,
        password_hash=auth_service.hash_password(payload.password) if payload.password else None,
        role=payload.role,
        department=payload.department,
        title=payload.title,
        line_user_id=payload.line_user_id,
        is_active=True,
    )
    return user_repo.create(new_user)


@router.get("/{employee_id}", response_model=UserResponse)
def get_employee(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Get employee by ID."""
    user_repo = UserRepository(db)
    user = user_repo.get_by_id(employee_id)
    if not user or user.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="員工不存在")
    return user


@router.put("/{employee_id}", response_model=UserResponse)
def update_employee(
    employee_id: int,
    payload: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Update employee (admin only)."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理員權限")

    user_repo = UserRepository(db)
    user = user_repo.get_by_id(employee_id)
    if not user or user.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="員工不存在")

    if payload.name is not None:
        user.name = payload.name
    if payload.email is not None:
        user.email = payload.email
    if payload.role is not None:
        user.role = payload.role
    if payload.department is not None:
        user.department = payload.department
    if payload.title is not None:
        user.title = payload.title
    if payload.line_user_id is not None:
        user.line_user_id = payload.line_user_id or None
    if payload.is_active is not None:
        user.is_active = payload.is_active

    return user_repo.update(user)


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(
    employee_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db_session),
):
    """Delete employee (admin only)."""
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="需要管理員權限")

    user_repo = UserRepository(db)
    user = user_repo.get_by_id(employee_id)
    if not user or user.company_id != current_user.company_id:
        raise HTTPException(status_code=404, detail="員工不存在")

    # Prevent self-deletion
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="無法刪除自己的帳號")

    user_repo.delete(user)