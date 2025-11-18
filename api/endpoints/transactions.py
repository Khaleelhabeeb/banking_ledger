from fastapi import APIRouter, Depends, HTTPException, status, Path, Query
from typing import List, Optional
from datetime import datetime
from models.user import User
from models.transaction import TransactionType
from services.transaction_service import TransactionService
from services.account_service import AccountService
from schemas.transaction_schema import TransactionResponse
from core.security import get_current_user
from dependencies import get_transaction_service, get_account_service
from core.exceptions import AccountNotFoundException


router = APIRouter(prefix="/accounts", tags=["transactions"])


@router.get("/{account_id}/transactions", response_model=List[TransactionResponse])
def get_transactions(
    account_id: str = Path(..., description="Account entity_id"),
    start_date: Optional[datetime] = Query(None, description="Filter by start date (inclusive)"),
    end_date: Optional[datetime] = Query(None, description="Filter by end date (inclusive)"),
    transaction_type: Optional[TransactionType] = Query(None, description="Filter by transaction type"),
    actor_id: Optional[str] = Query(None, description="Filter by actor ID"),
    current_user: User = Depends(get_current_user),
    transaction_service: TransactionService = Depends(get_transaction_service),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Get transaction history for account with optional filters.
    
    Args:
        account_id: Account entity_id
        start_date: Optional start date filter (inclusive)
        end_date: Optional end date filter (inclusive)
        transaction_type: Optional transaction type filter
        actor_id: Optional actor ID filter
        current_user: Authenticated user from JWT token
        transaction_service: TransactionService dependency
        account_service: AccountService dependency
        
    Returns:
        List of transactions matching filters
        
    Raises:
        HTTPException: 404 if account not found, 403 if not owner
    """
    try:
        # Check account exists and verify ownership
        account = account_service.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        if account.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this account"
            )
        
        # Get transactions with filters
        transactions = transaction_service.get_transactions(
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            actor_id=actor_id
        )
        
        return [
            TransactionResponse(
                id=t.id,
                account_id=t.account_id,
                amount=t.amount,
                type=t.type.value,
                actor_id=t.actor_id,
                timestamp=t.timestamp,
                account_version=t.account_version,
                reference=t.reference
            )
            for t in transactions
        ]
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
