from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from models.transaction import TransactionType


class TransactionResponse(BaseModel):
    """Schema for transaction response."""
    id: str = Field(..., description="Unique transaction identifier")
    account_id: str = Field(..., description="Account entity_id")
    amount: float = Field(..., description="Transaction amount")
    type: str = Field(..., description="Transaction type")
    actor_id: str = Field(..., description="ID of user who performed transaction")
    timestamp: datetime = Field(..., description="Transaction timestamp")
    account_version: str = Field(..., description="Account version after transaction")
    reference: Optional[str] = Field(None, description="Optional reference ID (e.g., for transfers)")
    
    class Config:
        from_attributes = True
