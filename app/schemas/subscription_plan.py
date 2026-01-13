from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class SubscriptionPlanBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    monthly_cost: float = Field(..., gt=0)
    fixed_cost: float = Field(default=5.0, ge=0)
    credits_included: int = Field(..., ge=0)
    bonus_credits: int = Field(default=0, ge=0)
    multiplier: float = Field(..., gt=0)
    purchase_rate: float = Field(default=1.0, ge=1.0)
    active: bool = Field(default=True)


class SubscriptionPlanCreate(SubscriptionPlanBase):
    tier: str = Field(..., min_length=1, max_length=50)


class SubscriptionPlanUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    monthly_cost: Optional[float] = Field(None, gt=0)
    fixed_cost: Optional[float] = Field(None, ge=0)
    credits_included: Optional[int] = Field(None, ge=0)
    bonus_credits: Optional[int] = Field(None, ge=0)
    multiplier: Optional[float] = Field(None, gt=0)
    purchase_rate: Optional[float] = Field(None, ge=1.0)
    active: Optional[bool] = None


class SubscriptionPlanResponse(SubscriptionPlanBase):
    tier: str
    total_credits: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
