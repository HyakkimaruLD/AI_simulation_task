from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from app.db.base import get_db
from app.core.security import verify_admin_token
from app.models import SubscriptionPlan, Subscription
from app.schemas.subscription_plan import (
    SubscriptionPlanCreate,
    SubscriptionPlanUpdate,
    SubscriptionPlanResponse
)
from typing import List

router = APIRouter(prefix="/api/admin/subscription-plans", tags=["Admin - Subscription Plans"])


@router.get("", response_model=List[SubscriptionPlanResponse])
async def get_all_plans(
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Отримання списку всіх тарифних планів"""
    query = select(SubscriptionPlan)
    if active_only:
        query = query.where(SubscriptionPlan.active == True)
    
    result = await db.execute(query)
    plans = result.scalars().all()
    
    plans_response = []
    for plan in plans:
        count_result = await db.execute(
            select(func.count(Subscription.user_id)).where(Subscription.tier == plan.tier)
        )
        users_count = count_result.scalar()
        
        plan_dict = {
            "tier": plan.tier,
            "name": plan.name,
            "monthly_cost": plan.monthly_cost,
            "fixed_cost": plan.fixed_cost,
            "credits_included": plan.credits_included,
            "bonus_credits": plan.bonus_credits,
            "multiplier": plan.multiplier,
            "purchase_rate": plan.purchase_rate,
            "active": plan.active,
            "total_credits": plan.total_credits,
            "created_at": plan.created_at,
            "updated_at": plan.updated_at,
        }
        plans_response.append(plan_dict)
    
    return plans_response


@router.post("", response_model=SubscriptionPlanResponse)
async def create_plan(
    plan: SubscriptionPlanCreate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Створення нового тарифного плану"""
    # Check if plan with this tier already exists
    result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.tier == plan.tier)
    )
    existing_plan = result.scalar_one_or_none()
    if existing_plan:
        raise HTTPException(status_code=400, detail="Plan with this tier already exists")
    
    new_plan = SubscriptionPlan(**plan.model_dump())
    db.add(new_plan)
    await db.commit()
    await db.refresh(new_plan)
    
    return new_plan


@router.put("/{tier}", response_model=SubscriptionPlanResponse)
async def update_plan(
    tier: str,
    plan_update: SubscriptionPlanUpdate,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Оновлення тарифного плану"""
    result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.tier == tier)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    update_data = plan_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(plan, field, value)
    
    await db.commit()
    await db.refresh(plan)
    
    return plan


@router.delete("/{tier}")
async def delete_plan(
    tier: str,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Видалення тарифного плану"""
    # Check if any users have this subscription
    count_result = await db.execute(
        select(func.count(Subscription.user_id)).where(Subscription.tier == tier)
    )
    users_count = count_result.scalar()
    
    if users_count > 0:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot delete plan: {users_count} users are subscribed to it"
        )
    
    result = await db.execute(
        delete(SubscriptionPlan).where(SubscriptionPlan.tier == tier)
    )
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    await db.commit()
    
    return {"success": True, "message": "Subscription plan deleted", "tier": tier}


@router.patch("/{tier}/multiplier")
async def update_multiplier(
    tier: str,
    multiplier: float,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Оновлення коефіцієнта списання для тарифного плану"""
    if multiplier <= 0:
        raise HTTPException(status_code=400, detail="Multiplier must be greater than 0")
    
    result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.tier == tier)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    old_multiplier = plan.multiplier
    plan.multiplier = multiplier
    
    await db.commit()
    await db.refresh(plan)
    
    return {
        "success": True,
        "tier": tier,
        "old_multiplier": old_multiplier,
        "new_multiplier": multiplier,
        "updated_at": plan.updated_at
    }


@router.patch("/{tier}/purchase-rate")
async def update_purchase_rate(
    tier: str,
    purchase_rate: float,
    db: AsyncSession = Depends(get_db),
    _: str = Depends(verify_admin_token)
):
    """Оновлення ставки покупки кредитів для тарифного плану"""
    if purchase_rate < 1.0:
        raise HTTPException(status_code=400, detail="Purchase rate must be >= 1.0")
    
    result = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.tier == tier)
    )
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    old_purchase_rate = plan.purchase_rate
    plan.purchase_rate = purchase_rate
    
    await db.commit()
    await db.refresh(plan)
    
    return {
        "success": True,
        "tier": tier,
        "old_purchase_rate": old_purchase_rate,
        "new_purchase_rate": purchase_rate,
        "updated_at": plan.updated_at
    }
