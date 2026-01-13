from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from app.models import User, Subscription, Transaction, SubscriptionPlan
from app.models.transaction import TransactionType, TransactionSource
from app.core.config import settings
from app.core.redis_client import CacheManager
from typing import Optional, Tuple
import uuid
from datetime import datetime


class CreditService:
    def __init__(self, db: AsyncSession, cache: CacheManager):
        self.db = db
        self.cache = cache
    
    async def get_user_with_subscription(self, user_id: str) -> Optional[User]:
        """Get user with subscription details"""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.subscription).selectinload(Subscription.plan))
            .where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def calculate_credits_to_charge(
        self, 
        cost_usd: float, 
        multiplier: float
    ) -> int:
        """Calculate credits to charge based on cost and multiplier"""
        credits = cost_usd * multiplier * settings.BASE_CREDIT_RATE
        return round(credits)
    
    async def calculate_credits_to_add(
        self,
        amount_usd: float,
        purchase_rate: float
    ) -> int:
        """Calculate credits to add based on amount and purchase rate"""
        credits = amount_usd * purchase_rate * settings.BASE_CREDIT_RATE
        return round(credits)
    
    async def check_credits_sufficient(
        self,
        user_id: str,
        required_credits: int
    ) -> Tuple[bool, int]:
        """Check if user has sufficient credits"""
        balance = await self.cache.get_user_balance(user_id)
        
        if balance is None:
            user = await self.get_user_with_subscription(user_id)
            if not user:
                return False, 0
            balance = user.credits_balance
            await self.cache.set_user_balance(user_id, balance)
        
        return balance >= required_credits, balance
    
    async def check_operation_exists(self, operation_id: str) -> Optional[Transaction]:
        """Check if operation already exists (idempotency)"""
        result = await self.db.execute(
            select(Transaction).where(Transaction.operation_id == operation_id)
        )
        return result.scalar_one_or_none()
    
    async def charge_credits(
        self,
        user_id: str,
        cost_usd: float,
        operation_id: str,
        description: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> Tuple[bool, Optional[Transaction], Optional[str]]:
        """
        Charge credits from user balance
        Returns: (success, transaction, error_message)
        """
        existing_txn = await self.check_operation_exists(operation_id)
        if existing_txn:
            return True, existing_txn, None
        
        user = await self.get_user_with_subscription(user_id)
        if not user:
            return False, None, "User not found"
        
        if not user.subscription:
            return False, None, "No active subscription"
        
        multiplier = user.subscription.plan.multiplier
        credits_to_charge = await self.calculate_credits_to_charge(cost_usd, multiplier)
        
        if user.credits_balance < credits_to_charge:
            return False, None, "Insufficient credits"
        
        transaction_id = f"txn_{uuid.uuid4().hex[:12]}"
        transaction = Transaction(
            id=transaction_id,
            user_id=user_id,
            type=TransactionType.CHARGE,
            operation_id=operation_id,
            credits_amount=-credits_to_charge,
            balance_before=user.credits_balance,
            balance_after=user.credits_balance - credits_to_charge,
            cost_usd=cost_usd,
            multiplier=multiplier,
            source=TransactionSource.GENERATION.value,
            description=description,
            metadata=metadata
        )
        
        new_balance = user.credits_balance - credits_to_charge
        user.credits_balance = new_balance
        user.total_credits_spent += credits_to_charge
        
        self.db.add(transaction)
        await self.db.commit()
        await self.db.refresh(transaction)
        
        await self.cache.invalidate_user_balance(user_id)
        
        return True, transaction, None
    
    async def add_credits(
        self,
        user_id: str,
        amount_usd: float,
        source: str,
        operation_id: str,
        description: Optional[str] = None,
        metadata: Optional[dict] = None
    ) -> Tuple[bool, Optional[Transaction], Optional[str]]:
        """
        Add credits to user balance
        Returns: (success, transaction, error_message)
        """
        existing_txn = await self.check_operation_exists(operation_id)
        if existing_txn:
            return True, existing_txn, None
        
        user = await self.get_user_with_subscription(user_id)
        if not user:
            return False, None, "User not found"
        
        purchase_rate = 1.0
        if user.subscription:
            purchase_rate = user.subscription.plan.purchase_rate
        
        credits_to_add = await self.calculate_credits_to_add(amount_usd, purchase_rate)

        transaction_id = f"txn_{uuid.uuid4().hex[:12]}"
        transaction = Transaction(
            id=transaction_id,
            user_id=user_id,
            type=TransactionType.ADD,
            operation_id=operation_id,
            credits_amount=credits_to_add,
            balance_before=user.credits_balance,
            balance_after=user.credits_balance + credits_to_add,
            cost_usd=amount_usd,
            purchase_rate=purchase_rate,
            source=source,
            description=description,
            metadata=metadata
        )
        
        new_balance = user.credits_balance + credits_to_add
        user.credits_balance = new_balance
        user.total_credits_earned += credits_to_add
        
        self.db.add(transaction)
        await self.db.commit()
        await self.db.refresh(transaction)

        await self.cache.invalidate_user_balance(user_id)
        
        return True, transaction, None
    
    async def update_subscription(
        self,
        user_id: str,
        subscription_tier: str,
        credits_to_add: int,
        operation_id: str
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Update user subscription
        Returns: (success, previous_tier, error_message)
        """
        user = await self.get_user_with_subscription(user_id)
        if not user:
            return False, None, "User not found"
        
        plan_result = await self.db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.tier == subscription_tier)
        )
        plan = plan_result.scalar_one_or_none()
        if not plan:
            return False, None, "Subscription plan not found"
        
        previous_tier = None
        if user.subscription:
            previous_tier = user.subscription.tier
            user.subscription.tier = subscription_tier
        else:
            subscription = Subscription(
                user_id=user_id,
                tier=subscription_tier
            )
            self.db.add(subscription)
        
        if credits_to_add > 0:
            transaction_id = f"txn_{uuid.uuid4().hex[:12]}"
            transaction = Transaction(
                id=transaction_id,
                user_id=user_id,
                type=TransactionType.SUBSCRIPTION,
                operation_id=operation_id,
                credits_amount=credits_to_add,
                balance_before=user.credits_balance,
                balance_after=user.credits_balance + credits_to_add,
                source=TransactionSource.SUBSCRIPTION.value,
                description=f"Subscription {subscription_tier} activated"
            )
            
            user.credits_balance += credits_to_add
            user.total_credits_earned += credits_to_add
            self.db.add(transaction)
        
        await self.db.commit()
        
        await self.cache.invalidate_user_cache(user_id)
        
        return True, previous_tier, None
