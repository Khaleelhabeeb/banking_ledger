from fastapi import APIRouter, Depends, HTTPException, status, Path
from typing import List
from models.user import User
from models.account import Account
from services.account_service import AccountService
from schemas.account_schema import (
    CreateAccountRequest,
    DepositRequest,
    WithdrawRequest,
    TransferRequest,
    AccountResponse,
    TransferResponse
)
from core.security import get_current_user
from dependencies import get_account_service
from core.exceptions import (
    AccountNotFoundException,
    AccountInactiveException,
    InvalidAmountException,
    InsufficientFundsException
)


router = APIRouter(prefix="/accounts", tags=["accounts"])


def account_to_response(account: Account) -> AccountResponse:
    """Convert Account model to AccountResponse schema."""
    return AccountResponse(
        entity_id=account.entity_id,
        version=account.version,
        owner_id=account.owner_id,
        balance=account.balance,
        currency=account.currency.value,
        active=account.active,
        changed_by_id=account.changed_by_id,
        changed_on=account.changed_on
    )


@router.get("", response_model=List[AccountResponse])
def list_accounts(
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    List all accounts owned by current user.
    
    Args:
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        List of accounts owned by current user
    """
    # Get all accounts for the current user
    accounts = account_service.account_repo.get_by_owner(current_user.id)
    return [account_to_response(account) for account in accounts]


@router.post("", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
def create_account(
    request: CreateAccountRequest,
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Create new account for current user.
    
    Args:
        request: Account creation parameters
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        Created account
        
    Raises:
        HTTPException: 400 if initial balance is negative
    """
    try:
        account = account_service.create_account(
            owner_id=current_user.id,
            currency=request.currency,
            initial_balance=request.initial_balance,
            actor_id=current_user.id
        )
        
        return account_to_response(account)
        
    except InvalidAmountException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{account_id}", response_model=AccountResponse)
def get_account(
    account_id: str = Path(..., description="Account entity_id"),
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Get current state of account.
    
    Args:
        account_id: Account entity_id
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        Current account state
        
    Raises:
        HTTPException: 404 if account not found, 403 if not owner
    """
    try:
        account = account_service.account_repo.get_latest(account_id)
        
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        # Check ownership
        if account.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this account"
            )
        
        return account_to_response(account)
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/{account_id}/versions", response_model=List[AccountResponse])
def get_account_versions(
    account_id: str = Path(..., description="Account entity_id"),
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Get version history for account.
    
    Args:
        account_id: Account entity_id
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        List of all account versions
        
    Raises:
        HTTPException: 404 if account not found, 403 if not owner
    """
    try:
        versions = account_service.get_versions(account_id)
        
        # Check ownership on first version
        if versions and versions[0].owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this account"
            )
        
        return [account_to_response(v) for v in versions]
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.post("/{account_id}/deposit", response_model=AccountResponse)
def deposit(
    account_id: str = Path(..., description="Account entity_id"),
    request: DepositRequest = ...,
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Deposit funds into account.
    
    Args:
        account_id: Account entity_id
        request: Deposit parameters
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        Updated account
        
    Raises:
        HTTPException: 400 if amount invalid, 404 if not found, 403 if not owner
    """
    try:
        # Check ownership first
        account = account_service.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        if account.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this account"
            )
        
        # Perform deposit
        updated_account = account_service.deposit(
            account_id=account_id,
            amount=request.amount,
            actor_id=current_user.id
        )
        
        return account_to_response(updated_account)
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except (InvalidAmountException, AccountInactiveException) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{account_id}/withdraw", response_model=AccountResponse)
def withdraw(
    account_id: str = Path(..., description="Account entity_id"),
    request: WithdrawRequest = ...,
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Withdraw funds from account.
    
    Args:
        account_id: Account entity_id
        request: Withdrawal parameters
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        Updated account
        
    Raises:
        HTTPException: 400 if amount invalid or insufficient funds, 404 if not found, 403 if not owner
    """
    try:
        # Check ownership first
        account = account_service.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        if account.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access this account"
            )
        
        # Perform withdrawal
        updated_account = account_service.withdraw(
            account_id=account_id,
            amount=request.amount,
            actor_id=current_user.id
        )
        
        return account_to_response(updated_account)
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except InsufficientFundsException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except (InvalidAmountException, AccountInactiveException) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/transfer", response_model=TransferResponse)
def transfer(
    request: TransferRequest,
    current_user: User = Depends(get_current_user),
    account_service: AccountService = Depends(get_account_service)
):
    """
    Transfer funds between accounts.
    
    Args:
        request: Transfer parameters
        current_user: Authenticated user from JWT token
        account_service: AccountService dependency
        
    Returns:
        Updated source and destination accounts
        
    Raises:
        HTTPException: 400 if amount invalid or insufficient funds, 404 if not found, 403 if not owner
    """
    try:
        # Check ownership of source account
        from_account = account_service.account_repo.get_latest(request.from_account_id)
        if not from_account:
            raise AccountNotFoundException(f"Source account {request.from_account_id} not found")
        
        if from_account.owner_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to access source account"
            )
        
        # Perform transfer
        updated_from, updated_to = account_service.transfer(
            from_account_id=request.from_account_id,
            to_account_id=request.to_account_id,
            amount=request.amount,
            actor_id=current_user.id
        )
        
        return TransferResponse(
            from_account=account_to_response(updated_from),
            to_account=account_to_response(updated_to)
        )
        
    except AccountNotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except InsufficientFundsException as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except (InvalidAmountException, AccountInactiveException) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
