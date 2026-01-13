from sqlalchemy import Column, String, Integer, Float, ForeignKey, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.db.base import Base
import enum


class TransactionType(str, enum.Enum):
    CHARGE = "charge"
    ADD = "add"
    SUBSCRIPTION = "subscription"
    REFUND = "refund"


class TransactionSource(str, enum.Enum):
    PURCHASE = "purchase"
    SUBSCRIPTION = "subscription"
    BONUS = "bonus"
    REFUND = "refund"
    GENERATION = "generation"


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(String(100), primary_key=True, index=True)
    user_id = Column(String(100), ForeignKey("users.id"), nullable=False, index=True)
    type = Column(SQLEnum(TransactionType), nullable=False)
    operation_id = Column(String(100), unique=True, nullable=False, index=True)
    
    # Credits
    credits_amount = Column(Integer, nullable=False)  # Позитивне для додавання, негативне для списання
    balance_before = Column(Integer, nullable=False)
    balance_after = Column(Integer, nullable=False)
    
    # Cost details
    cost_usd = Column(Float, nullable=True)
    multiplier = Column(Float, nullable=True)
    purchase_rate = Column(Float, nullable=True)
    
    # Metadata
    source = Column(String(50), nullable=True)
    description = Column(String(500), nullable=True)
    transactionMetadata = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    # Relationships
    user = relationship("User", back_populates="transactions")
