from rococo.models import VersionedModel
from enum import Enum
from typing import Optional
from datetime import datetime
from dataclasses import dataclass, field, replace
import uuid


class Currency(Enum):
    """Supported currency types for accounts"""
    NGN = "NGN"
    USD = "USD"
    EUR = "EUR"


@dataclass
class Account(VersionedModel):
    """
    Versioned bank account model using Rococo framework.
    Each operation creates a new immutable version.
    """
    owner_id: str = field(default_factory=str)
    balance: float = 0.0
    currency: Currency = Currency.USD
    
    def deposit(self, amount: float, actor_id: str) -> 'Account':
        """
        Create new version with increased balance.
        
        Args:
            amount: Amount to deposit (must be positive)
            actor_id: ID of user performing the deposit
            
        Returns:
            New Account version with updated balance
            
        Raises:
            ValueError: If amount is not positive
        """
        if amount <= 0:
            raise ValueError("Deposit amount must be positive")
        
        new_balance = self.balance + amount
        return replace(
            self,
            balance=new_balance,
            changed_by_id=actor_id,
            changed_on=datetime.utcnow(),
            previous_version=self.version,
            version=str(uuid.uuid4())
        )
    
    def withdraw(self, amount: float, actor_id: str) -> 'Account':
        """
        Create new version with decreased balance.
        
        Args:
            amount: Amount to withdraw (must be positive)
            actor_id: ID of user performing the withdrawal
            
        Returns:
            New Account version with updated balance
            
        Raises:
            ValueError: If amount is not positive or exceeds balance
        """
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive")
        
        if amount > self.balance:
            raise ValueError(f"Insufficient funds: balance {self.balance}, withdrawal {amount}")
        
        new_balance = self.balance - amount
        return replace(
            self,
            balance=new_balance,
            changed_by_id=actor_id,
            changed_on=datetime.utcnow(),
            previous_version=self.version,
            version=str(uuid.uuid4())
        )
    
    def to_dict(self) -> dict:
        """
        Serialize account to dictionary with Currency enum handling.
        
        Returns:
            Dictionary representation of the account
        """
        # Use Rococo's built-in as_dict and add currency conversion
        data = self.as_dict()
        data["currency"] = self.currency.value
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Account':
        """
        Deserialize account from dictionary with Currency enum handling.
        
        Args:
            data: Dictionary containing account data
            
        Returns:
            Account instance
        """
        # Handle Currency enum
        if "currency" in data and isinstance(data["currency"], str):
            data["currency"] = Currency(data["currency"])
        
        # Use Rococo's built-in from_dict
        return super(Account, cls).from_dict(data)
    
    def __repr__(self) -> str:
        return (
            f"Account(entity_id={self.entity_id}, version={self.version}, "
            f"balance={self.balance}, currency={self.currency.value})"
        )
