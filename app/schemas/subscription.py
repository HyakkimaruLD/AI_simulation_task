from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class SubscriptionPlanInfo(BaseModel):
    tier: str
    name: str
    monthly_cost: float
    fixed_cost: float
    credits_included: int
    bonus_credits: int
    total_credits: int
    multiplier: float
    purchase_rate: float


class CreditsInfoDetailed(BaseModel):
    balance: int
    total_earned: int
    total_spent: int


class SubscriptionResponse(BaseModel):
    subscription: Optional[SubscriptionPlanInfo] = None
    credits: CreditsInfoDetailed


class SubscriptionUpdateRequest(BaseModel):
    user_id: str
    subscription_tier: str = Field(..., min_length=1)
    credits_to_add: int = Field(..., ge=0)
    operation_id: str = Field(..., min_length=1)


class SubscriptionUpdateResponse(BaseModel):
    success: bool
    user_id: str
    previous_tier: Optional[str] = None
    new_tier: str
    credits_added: int
    new_balance: int
    multiplier: float
    purchase_rate: float
