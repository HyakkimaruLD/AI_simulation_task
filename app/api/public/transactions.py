from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.base import get_db
from app.core.security import get_current_user_id
from app.models import Transaction
from app.schemas.transaction import TransactionResponse, TransactionListResponse

router = APIRouter(prefix="/api/v1", tags=["Public - Transactions"])


@router.get("/transactions", response_model=TransactionListResponse)
async def get_transactions(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    type: str = Query(default=None),
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db)
):
    """Історія транзакцій користувача"""
    count_query = select(func.count(Transaction.id)).where(Transaction.user_id == user_id)
    if type:
        count_query = count_query.where(Transaction.type == type)
    
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    query = (
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    
    if type:
        query = query.where(Transaction.type == type)
    
    result = await db.execute(query)
    transactions = result.scalars().all()
    
    return TransactionListResponse(
        total=total,
        limit=limit,
        offset=offset,
        transactions=[
            TransactionResponse.from_orm_transaction(txn)
            for txn in transactions
        ]
    )
