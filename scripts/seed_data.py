"""Script to seed initial data"""
import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import async_session_maker
from app.models import User, SubscriptionPlan, Subscription, Transaction
from app.models.transaction import TransactionType, TransactionSource
import uuid


async def seed_subscription_plans(db: AsyncSession):
    """Seed subscription plans"""
    plans = [
        SubscriptionPlan(
            tier="basic",
            name="Базова",
            monthly_cost=9.99,
            fixed_cost=5.0,
            credits_included=49900,
            bonus_credits=0,
            multiplier=2.0,
            purchase_rate=1.0,
            active=True
        ),
        SubscriptionPlan(
            tier="standard",
            name="Середня",
            monthly_cost=19.99,
            fixed_cost=5.0,
            credits_included=149900,
            bonus_credits=20000,
            multiplier=1.9,
            purchase_rate=1.1,
            active=True
        ),
        SubscriptionPlan(
            tier="premium",
            name="Преміум",
            monthly_cost=29.99,
            fixed_cost=5.0,
            credits_included=249900,
            bonus_credits=40000,
            multiplier=1.8,
            purchase_rate=1.15,
            active=True
        )
    ]
    
    for plan in plans:
        db.add(plan)
    
    await db.commit()
    print("✅ Subscription plans seeded")


async def seed_test_users(db: AsyncSession):
    """Seed test users"""
    users = [
        {
            "id": "user_test_1",
            "email": "basic@test.com",
            "name": "Basic User",
            "tier": "basic",
            "credits": 49900
        },
        {
            "id": "user_test_2",
            "email": "standard@test.com",
            "name": "Standard User",
            "tier": "standard",
            "credits": 169900
        },
        {
            "id": "user_test_3",
            "email": "premium@test.com",
            "name": "Premium User",
            "tier": "premium",
            "credits": 289900
        }
    ]
    
    for user_data in users:
        user = User(
            id=user_data["id"],
            email=user_data["email"],
            name=user_data["name"],
            credits_balance=user_data["credits"],
            total_credits_earned=user_data["credits"],
            total_credits_spent=0
        )
        db.add(user)
        
        subscription = Subscription(
            user_id=user_data["id"],
            tier=user_data["tier"]
        )
        db.add(subscription)
        
        transaction = Transaction(
            id=f"txn_seed_{uuid.uuid4().hex[:12]}",
            user_id=user_data["id"],
            type=TransactionType.SUBSCRIPTION,
            operation_id=f"op_seed_{user_data['id']}",
            credits_amount=user_data["credits"],
            balance_before=0,
            balance_after=user_data["credits"],
            source=TransactionSource.SUBSCRIPTION.value,
            description=f"Initial subscription {user_data['tier']}"
        )
        db.add(transaction)
    
    await db.commit()
    print("✅ Test users seeded")


async def main():
    async with async_session_maker() as db:
        print("🌱 Seeding database...")
        await seed_subscription_plans(db)
        await seed_test_users(db)
        print("✅ Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(main())
