from enum import Enum
from typing import Optional
from datetime import datetime
import uuid


class TransactionType(Enum):
    """Types of transactions that can be performed on accounts"""
    DEPOSIT = "deposit"
    WITHDRAWAL = "withdrawal"
    TRANSFER_OUT = "transfer_out"
    TRANSFER_IN = "transfer_in"


class Transaction:
    """
    Immutable transaction log entry.
    Records all account operations for audit trail.
    """
    
    def __init__(
        self,
        account_id: str,
        amount: float,
        type: TransactionType,
        actor_id: str,
        account_version: int,
        id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        reference: Optional[str] = None
    ):
        self.id = id or str(uuid.uuid4())
        self.account_id = account_id
        self.amount = amount
        self.type = type if isinstance(type, TransactionType) else TransactionType(type)
        self.actor_id = actor_id
        self.timestamp = timestamp or datetime.utcnow()
        self.account_version = account_version
        self.reference = reference
    
    def to_dict(self) -> dict:
        """
        Serialize transaction to dictionary.
        
        Returns:
            Dictionary representation of the transaction
        """
        return {
            "id": self.id,
            "account_id": self.account_id,
            "amount": self.amount,
            "type": self.type.value,
            "actor_id": self.actor_id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "account_version": self.account_version,
            "reference": self.reference
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Transaction':
        """
        Deserialize transaction from dictionary.
        
        Args:
            data: Dictionary containing transaction data
            
        Returns:
            Transaction instance
        """
        # Handle datetime deserialization
        if data.get("timestamp") and isinstance(data["timestamp"], str):
            data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        
        # Handle TransactionType enum
        if "type" in data and isinstance(data["type"], str):
            data["type"] = TransactionType(data["type"])
        
        return cls(**data)
    
    def __repr__(self) -> str:
        return (
            f"Transaction(id={self.id}, account_id={self.account_id}, "
            f"type={self.type.value}, amount={self.amount})"
        )
