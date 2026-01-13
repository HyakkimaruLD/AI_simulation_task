from pydantic import BaseModel, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime


class TransactionResponse(BaseModel):
    id: str
    type: str
    date: datetime
    cost_usd: Optional[float] = None
    credits: int
    balance_after: int
    description: Optional[str] = None
    operation_id: str
    metadata: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_transaction(cls, transaction):
        """Helper method to create response from Transaction model"""
        return cls(
            id=transaction.id,
            type=transaction.type.value,
            date=transaction.created_at,
            cost_usd=transaction.cost_usd,
            credits=transaction.credits_amount,
            balance_after=transaction.balance_after,
            description=transaction.description,
            operation_id=transaction.operation_id,
            metadata=(
                transaction.metadata
                if isinstance(transaction.metadata, dict)
                else None
            )
        )


class TransactionListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    transactions: list[TransactionResponse]
