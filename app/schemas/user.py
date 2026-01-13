from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional
from datetime import datetime


class CreditsInfo(BaseModel):
    balance: int
    total_earned: int
    total_spent: int


class UserBase(BaseModel):
    email: EmailStr
    name: Optional[str] = None


class UserCreate(UserBase):
    id: str = Field(..., min_length=1, max_length=100)


class UserResponse(UserBase):
    id: str
    credits: CreditsInfo
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_user(cls, user):
        """Helper method to create response from User model"""
        return cls(
            id=user.id,
            email=user.email,
            name=user.name,
            credits=CreditsInfo(
                balance=user.credits_balance,
                total_earned=user.total_credits_earned,
                total_spent=user.total_credits_spent
            ),
            created_at=user.created_at,
            updated_at=user.updated_at
        )
