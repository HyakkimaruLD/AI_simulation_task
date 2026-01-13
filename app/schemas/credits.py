from pydantic import BaseModel, Field
from typing import Optional, Dict, Any


class CreditCheckRequest(BaseModel):
    required_credits: Optional[int] = Field(None, ge=0)


class CreditCheckResponse(BaseModel):
    user_id: str
    has_subscription: bool
    subscription_tier: Optional[str] = None
    balance: int
    sufficient: bool
    multiplier: Optional[float] = None


class CreditCalculateRequest(BaseModel):
    user_id: str
    cost_usd: float = Field(..., gt=0)


class CreditCalculateResponse(BaseModel):
    user_id: str
    cost_usd: float
    credits_to_charge: int
    multiplier: float
    current_balance: int
    balance_after: int
    sufficient: bool


class CreditChargeRequest(BaseModel):
    user_id: str
    cost_usd: float = Field(..., gt=0)
    operation_id: str = Field(..., min_length=1)
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class CreditChargeResponse(BaseModel):
    success: bool
    transaction_id: Optional[str] = None
    user_id: str
    cost_usd: Optional[float] = None
    credits_charged: Optional[int] = None
    balance_before: Optional[int] = None
    balance_after: Optional[int] = None
    operation_id: str
    error: Optional[str] = None
    required_credits: Optional[int] = None
    current_balance: Optional[int] = None
    deficit: Optional[int] = None


class CreditAddRequest(BaseModel):
    user_id: str
    amount_usd: float = Field(..., gt=0)
    source: str = Field(default="purchase")
    operation_id: str = Field(..., min_length=1)
    description: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class CreditAddResponse(BaseModel):
    success: bool
    transaction_id: str
    user_id: str
    amount_usd: float
    credits_added: int
    purchase_rate: float
    balance_before: int
    balance_after: int
    operation_id: str


class SubscriptionInfo(BaseModel):
    tier: str
    monthly_cost: float
    multiplier: float
    purchase_rate: float


class CreditsBalance(BaseModel):
    balance: int
    total_earned: int
    total_spent: int


class BalanceResponse(BaseModel):
    user_id: str
    subscription: Optional[SubscriptionInfo] = None
    credits: CreditsBalance
