from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import get_db
from app.core.redis_client import get_redis, CacheManager
from app.core.security import verify_internal_token
from app.services.credit_service import CreditService
from app.schemas.credits import (
    CreditCheckRequest,
    CreditCheckResponse,
    CreditCalculateRequest,
    CreditCalculateResponse,
    CreditChargeRequest,
    CreditChargeResponse,
    CreditAddRequest,
    CreditAddResponse,
    BalanceResponse,
    SubscriptionInfo as SubscriptionInfoSchema,
    CreditsBalance
)
from app.schemas.subscription import SubscriptionUpdateRequest, SubscriptionUpdateResponse

router = APIRouter(prefix="/api/internal/credits", tags=["Internal - Credits"])


@router.get("/check/{user_id}", response_model=CreditCheckResponse)
async def check_credits(
    user_id: str,
    required_credits: int = 0,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Перевірка наявності кредитів у користувача"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    user = await service.get_user_with_subscription(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    has_subscription = user.subscription is not None
    subscription_tier = user.subscription.tier if user.subscription else None
    multiplier = user.subscription.plan.multiplier if user.subscription else None
    
    sufficient = True
    if required_credits > 0:
        sufficient = user.credits_balance >= required_credits
    
    return CreditCheckResponse(
        user_id=user_id,
        has_subscription=has_subscription,
        subscription_tier=subscription_tier,
        balance=user.credits_balance,
        sufficient=sufficient,
        multiplier=multiplier
    )


@router.post("/calculate", response_model=CreditCalculateResponse)
async def calculate_credits(
    request: CreditCalculateRequest,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Розрахунок вартості операції без списання"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    user = await service.get_user_with_subscription(request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not user.subscription:
        raise HTTPException(status_code=400, detail="No active subscription")
    
    multiplier = user.subscription.plan.multiplier
    credits_to_charge = await service.calculate_credits_to_charge(request.cost_usd, multiplier)
    
    balance_after = user.credits_balance - credits_to_charge
    sufficient = balance_after >= 0
    
    return CreditCalculateResponse(
        user_id=request.user_id,
        cost_usd=request.cost_usd,
        credits_to_charge=credits_to_charge,
        multiplier=multiplier,
        current_balance=user.credits_balance,
        balance_after=balance_after,
        sufficient=sufficient
    )


@router.post("/charge", response_model=CreditChargeResponse)
async def charge_credits(
    request: CreditChargeRequest,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Списання кредитів (atomic операція)"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    success, transaction, error = await service.charge_credits(
        user_id=request.user_id,
        cost_usd=request.cost_usd,
        operation_id=request.operation_id,
        description=request.description,
        metadata=request.metadata
    )
    
    if not success:
        if error == "Insufficient credits":
            user = await service.get_user_with_subscription(request.user_id)
            if user and user.subscription:
                multiplier = user.subscription.plan.multiplier
                credits_required = await service.calculate_credits_to_charge(request.cost_usd, multiplier)
                deficit = credits_required - user.credits_balance
                
                return CreditChargeResponse(
                    success=False,
                    user_id=request.user_id,
                    operation_id=request.operation_id,
                    error="insufficient_credits",
                    required_credits=credits_required,
                    current_balance=user.credits_balance,
                    deficit=deficit
                )
        
        raise HTTPException(status_code=400, detail=error)
    
    return CreditChargeResponse(
        success=True,
        transaction_id=transaction.id,
        user_id=request.user_id,
        cost_usd=request.cost_usd,
        credits_charged=abs(transaction.credits_amount),
        balance_before=transaction.balance_before,
        balance_after=transaction.balance_after,
        operation_id=request.operation_id
    )


@router.post("/add", response_model=CreditAddResponse)
async def add_credits(
    request: CreditAddRequest,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Додавання кредитів (поповнення балансу)"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    user = await service.get_user_with_subscription(request.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    purchase_rate = 1.0
    if user.subscription:
        purchase_rate = user.subscription.plan.purchase_rate
    
    success, transaction, error = await service.add_credits(
        user_id=request.user_id,
        amount_usd=request.amount_usd,
        source=request.source,
        operation_id=request.operation_id,
        description=request.description,
        metadata=request.metadata
    )
    
    if not success:
        raise HTTPException(status_code=400, detail=error)
    
    return CreditAddResponse(
        success=True,
        transaction_id=transaction.id,
        user_id=request.user_id,
        amount_usd=request.amount_usd,
        credits_added=transaction.credits_amount,
        purchase_rate=purchase_rate,
        balance_before=transaction.balance_before,
        balance_after=transaction.balance_after,
        operation_id=request.operation_id
    )


@router.get("/balance/{user_id}", response_model=BalanceResponse)
async def get_balance(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Отримання балансу користувача"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    user = await service.get_user_with_subscription(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    subscription_info = None
    if user.subscription:
        subscription_info = SubscriptionInfoSchema(
            tier=user.subscription.tier,
            monthly_cost=user.subscription.plan.monthly_cost,
            multiplier=user.subscription.plan.multiplier,
            purchase_rate=user.subscription.plan.purchase_rate
        )
    
    return BalanceResponse(
        user_id=user_id,
        subscription=subscription_info,
        credits=CreditsBalance(
            balance=user.credits_balance,
            total_earned=user.total_credits_earned,
            total_spent=user.total_credits_spent
        )
    )


@router.post("/subscription/update", response_model=SubscriptionUpdateResponse)
async def update_subscription(
    request: SubscriptionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis),
    _: str = Depends(verify_internal_token)
):
    """Оновлення підписки користувача"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    success, previous_tier, error = await service.update_subscription(
        user_id=request.user_id,
        subscription_tier=request.subscription_tier,
        credits_to_add=request.credits_to_add,
        operation_id=request.operation_id
    )
    
    if not success:
        raise HTTPException(status_code=400, detail=error)

    user = await service.get_user_with_subscription(request.user_id)
    
    return SubscriptionUpdateResponse(
        success=True,
        user_id=request.user_id,
        previous_tier=previous_tier,
        new_tier=request.subscription_tier,
        credits_added=request.credits_to_add,
        new_balance=user.credits_balance,
        multiplier=user.subscription.plan.multiplier,
        purchase_rate=user.subscription.plan.purchase_rate
    )
