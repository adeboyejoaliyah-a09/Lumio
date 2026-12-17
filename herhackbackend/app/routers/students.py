from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.student import User
from app.routers.auth import get_current_user


router = APIRouter(prefix="/api/v1/students", tags=["students"])


class StudentProfile(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: str
    full_name: str
    education_level: str
    created_at: datetime


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    education_level: Optional[str] = None

    @field_validator("full_name", "education_level")
    @classmethod
    def reject_blank_values(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("This field must not be blank")
        return value.strip() if value is not None else None


@router.get("/me", response_model=StudentProfile)
async def get_student_profile(
    current_user: User = Depends(get_current_user),
) -> User:
    return current_user


@router.patch("/me", response_model=StudentProfile)
async def update_student_profile(
    profile: StudentProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
) -> User:
    changes = profile.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one profile field to update",
        )

    for field, value in changes.items():
        setattr(current_user, field, value)
    current_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(current_user)
    return current_user
