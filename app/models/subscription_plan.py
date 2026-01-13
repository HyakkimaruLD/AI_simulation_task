from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime
from sqlalchemy.sql import func
from app.db.base import Base


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"

    tier = Column(String(50), primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    monthly_cost = Column(Float, nullable=False)
    fixed_cost = Column(Float, nullable=False, default=5.0)
    credits_included = Column(Integer, nullable=False)
    bonus_credits = Column(Integer, nullable=False, default=0)
    multiplier = Column(Float, nullable=False)
    purchase_rate = Column(Float, nullable=False, default=1.0)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    @property
    def total_credits(self) -> int:
        """Загальна кількість кредитів (включено + бонус)"""
        return self.credits_included + self.bonus_credits
