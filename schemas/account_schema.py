from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from models.account import Currency


class CreateAccountRequest(BaseModel):
    """Schema for creating a new account."""
    currency: Currency = Field(default=Currency.USD, description="Account currency")
    initial_balance: float = Field(default=0.0, ge=0, description="Initial account balance")


class DepositRequest(BaseModel):
    """Schema for deposit request."""
    amount: float = Field(..., gt=0, description="Amount to deposit (must be positive)")


class WithdrawRequest(BaseModel):
    """Schema for withdrawal request."""
    amount: float = Field(..., gt=0, description="Amount to withdraw (must be positive)")


class TransferRequest(BaseModel):
    """Schema for transfer request."""
    from_account_id: str = Field(..., description="Source account entity_id")
    to_account_id: str = Field(..., description="Destination account entity_id")
    amount: float = Field(..., gt=0, description="Amount to transfer (must be positive)")


class AccountResponse(BaseModel):
    """Schema for account response."""
    entity_id: str = Field(..., description="Unique account identifier")
    version: str = Field(..., description="Current version identifier")
    owner_id: str = Field(..., description="Account owner user ID")
    balance: float = Field(..., description="Current account balance")
    currency: str = Field(..., description="Account currency")
    active: bool = Field(..., description="Whether account is active")
    changed_by_id: Optional[str] = Field(None, description="ID of user who made last change")
    changed_on: Optional[datetime] = Field(None, description="Timestamp of last change")
    
    class Config:
        from_attributes = True


class TransferResponse(BaseModel):
    """Schema for transfer response."""
    from_account: AccountResponse = Field(..., description="Updated source account")
    to_account: AccountResponse = Field(..., description="Updated destination account")
