from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.base import get_db
from app.core.redis_client import get_redis, CacheManager
from app.core.security import get_current_user_id
from app.services.credit_service import CreditService
from app.models import SubscriptionPlan
from app.schemas.subscription import SubscriptionResponse, SubscriptionPlanInfo, CreditsInfoDetailed
from typing import List

router = APIRouter(prefix="/api/v1", tags=["Public - Subscription"])


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    redis = Depends(get_redis)
):
    """Отримання інформації про підписку користувача"""
    cache = CacheManager(redis)
    service = CreditService(db, cache)
    
    user = await service.get_user_with_subscription(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    subscription_info = None
    if user.subscription:
        plan = user.subscription.plan
        subscription_info = SubscriptionPlanInfo(
            tier=plan.tier,
            name=plan.name,
            monthly_cost=plan.monthly_cost,
            fixed_cost=plan.fixed_cost,
            credits_included=plan.credits_included,
            bonus_credits=plan.bonus_credits,
            total_credits=plan.total_credits,
            multiplier=plan.multiplier,
            purchase_rate=plan.purchase_rate
        )
    
    return SubscriptionResponse(
        subscription=subscription_info,
        credits=CreditsInfoDetailed(
            balance=user.credits_balance,
            total_earned=user.total_credits_earned,
            total_spent=user.total_credits_spent
        )
    )


@router.get("/subscription/plans", response_model=List[SubscriptionPlanInfo])
async def get_subscription_plans(
    db: AsyncSession = Depends(get_db)
):
    """Отримання доступних тарифних планів"""
    result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.active == True)
    )
    plans = result.scalars().all()
    
    return [
        SubscriptionPlanInfo(
            tier=plan.tier,
            name=plan.name,
            monthly_cost=plan.monthly_cost,
            fixed_cost=plan.fixed_cost,
            credits_included=plan.credits_included,
            bonus_credits=plan.bonus_credits,
            total_credits=plan.total_credits,
            multiplier=plan.multiplier,
            purchase_rate=plan.purchase_rate
        )
        for plan in plans
    ]
