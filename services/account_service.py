from typing import List, Optional
import uuid
from datetime import datetime
from repositories.account_repo import AccountRepository
from repositories.transaction_repo import TransactionRepository
from core.messaging import MessagePublisher
from models.account import Account, Currency
from models.transaction import Transaction, TransactionType
from core.exceptions import (
    AccountNotFoundException,
    AccountInactiveException,
    InvalidAmountException,
    InsufficientFundsException
)


class AccountService:
    """
    Service layer for account operations.
    Handles account creation, deposits, withdrawals, transfers, and balance queries.
    """
    
    def __init__(
        self,
        account_repo: AccountRepository,
        transaction_service: 'TransactionService',
        message_publisher: MessagePublisher
    ):
        """
        Initialize AccountService with dependencies.
        
        Args:
            account_repo: Repository for account persistence
            transaction_service: Service for transaction logging
            message_publisher: Publisher for event notifications
        """
        self.account_repo = account_repo
        self.transaction_service = transaction_service
        self.message_publisher = message_publisher
    
    def create_account(
        self,
        owner_id: str,
        currency: Currency = Currency.USD,
        initial_balance: float = 0.0,
        actor_id: Optional[str] = None
    ) -> Account:
        """
        Create new account with initial version.
        
        Args:
            owner_id: ID of the account owner
            currency: Currency type for the account
            initial_balance: Starting balance (default: 0.0)
            actor_id: ID of user creating the account
            
        Returns:
            New Account instance
            
        Raises:
            InvalidAmountException: If initial_balance is negative
        """
        if initial_balance < 0:
            raise InvalidAmountException("Initial balance cannot be negative")
        
        # Create new account with initial version
        account = Account(
            entity_id=str(uuid.uuid4()),
            version=str(uuid.uuid4()),
            owner_id=owner_id,
            balance=initial_balance,
            currency=currency,
            active=True,
            changed_by_id=actor_id or owner_id,
            changed_on=datetime.utcnow(),
            previous_version=None
        )
        
        # Save account
        saved_account = self.account_repo.save(account)
        
        # Log initial deposit if balance > 0
        if initial_balance > 0:
            self.transaction_service.log_transaction(
                account_id=saved_account.entity_id,
                amount=initial_balance,
                transaction_type=TransactionType.DEPOSIT,
                actor_id=actor_id or owner_id,
                account_version=saved_account.version
            )
        
        # Publish account created event
        self.message_publisher.publish_account_updated(saved_account)
        
        return saved_account

    def deposit(
        self,
        account_id: str,
        amount: float,
        actor_id: str
    ) -> Account:
        """
        Deposit funds into account.
        Validates amount, gets latest version, creates new version, saves, logs transaction, publishes event.
        
        Args:
            account_id: Account entity_id
            amount: Amount to deposit
            actor_id: ID of user performing deposit
            
        Returns:
            Updated Account instance
            
        Raises:
            AccountNotFoundException: If account doesn't exist
            AccountInactiveException: If account is inactive
            InvalidAmountException: If amount is not positive
        """
        # Validate amount
        if amount <= 0:
            raise InvalidAmountException("Deposit amount must be positive")
        
        # Get latest version
        account = self.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        # Validate active status
        if not account.active:
            raise AccountInactiveException(f"Account {account_id} is inactive")
        
        # Create new version with updated balance
        updated_account = account.deposit(amount, actor_id)
        
        # Save new version
        saved_account = self.account_repo.save(updated_account)
        
        # Log transaction
        self.transaction_service.log_transaction(
            account_id=saved_account.entity_id,
            amount=amount,
            transaction_type=TransactionType.DEPOSIT,
            actor_id=actor_id,
            account_version=saved_account.version
        )
        
        # Publish event
        self.message_publisher.publish_account_updated(saved_account)
        
        return saved_account
    
    def withdraw(
        self,
        account_id: str,
        amount: float,
        actor_id: str
    ) -> Account:
        """
        Withdraw funds from account.
        Validates amount and balance, creates new version, saves, logs transaction, publishes event.
        
        Args:
            account_id: Account entity_id
            amount: Amount to withdraw
            actor_id: ID of user performing withdrawal
            
        Returns:
            Updated Account instance
            
        Raises:
            AccountNotFoundException: If account doesn't exist
            AccountInactiveException: If account is inactive
            InvalidAmountException: If amount is not positive
            InsufficientFundsException: If balance is insufficient
        """
        # Validate amount
        if amount <= 0:
            raise InvalidAmountException("Withdrawal amount must be positive")
        
        # Get latest version
        account = self.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        # Validate active status
        if not account.active:
            raise AccountInactiveException(f"Account {account_id} is inactive")
        
        # Validate balance (will also be checked in account.withdraw())
        if amount > account.balance:
            raise InsufficientFundsException(
                f"Insufficient funds: balance {account.balance}, withdrawal {amount}"
            )
        
        # Create new version with updated balance
        updated_account = account.withdraw(amount, actor_id)
        
        # Save new version
        saved_account = self.account_repo.save(updated_account)
        
        # Log transaction
        self.transaction_service.log_transaction(
            account_id=saved_account.entity_id,
            amount=amount,
            transaction_type=TransactionType.WITHDRAWAL,
            actor_id=actor_id,
            account_version=saved_account.version
        )
        
        # Publish event
        self.message_publisher.publish_account_updated(saved_account)
        
        return saved_account
    
    def transfer(
        self,
        from_account_id: str,
        to_account_id: str,
        amount: float,
        actor_id: str
    ) -> tuple[Account, Account]:
        """
        Transfer funds between accounts.
        Validates both accounts, creates withdrawal and deposit versions, saves both,
        logs transactions, publishes events.
        
        Args:
            from_account_id: Source account entity_id
            to_account_id: Destination account entity_id
            amount: Amount to transfer
            actor_id: ID of user performing transfer
            
        Returns:
            Tuple of (updated_from_account, updated_to_account)
            
        Raises:
            AccountNotFoundException: If either account doesn't exist
            AccountInactiveException: If either account is inactive
            InvalidAmountException: If amount is not positive
            InsufficientFundsException: If source account has insufficient funds
        """
        # Validate amount
        if amount <= 0:
            raise InvalidAmountException("Transfer amount must be positive")
        
        # Get both accounts
        from_account = self.account_repo.get_latest(from_account_id)
        if not from_account:
            raise AccountNotFoundException(f"Source account {from_account_id} not found")
        
        to_account = self.account_repo.get_latest(to_account_id)
        if not to_account:
            raise AccountNotFoundException(f"Destination account {to_account_id} not found")
        
        # Validate both accounts are active
        if not from_account.active:
            raise AccountInactiveException(f"Source account {from_account_id} is inactive")
        
        if not to_account.active:
            raise AccountInactiveException(f"Destination account {to_account_id} is inactive")
        
        # Validate balance
        if amount > from_account.balance:
            raise InsufficientFundsException(
                f"Insufficient funds in source account: balance {from_account.balance}, transfer {amount}"
            )
        
        # Create withdrawal version for source account
        updated_from_account = from_account.withdraw(amount, actor_id)
        saved_from_account = self.account_repo.save(updated_from_account)
        
        # Create deposit version for destination account
        updated_to_account = to_account.deposit(amount, actor_id)
        saved_to_account = self.account_repo.save(updated_to_account)
        
        # Generate transfer reference
        transfer_ref = str(uuid.uuid4())
        
        # Log transactions for both accounts
        self.transaction_service.log_transaction(
            account_id=saved_from_account.entity_id,
            amount=amount,
            transaction_type=TransactionType.TRANSFER_OUT,
            actor_id=actor_id,
            account_version=saved_from_account.version,
            reference=transfer_ref
        )
        
        self.transaction_service.log_transaction(
            account_id=saved_to_account.entity_id,
            amount=amount,
            transaction_type=TransactionType.TRANSFER_IN,
            actor_id=actor_id,
            account_version=saved_to_account.version,
            reference=transfer_ref
        )
        
        # Publish events for both accounts
        self.message_publisher.publish_account_updated(saved_from_account)
        self.message_publisher.publish_account_updated(saved_to_account)
        
        return saved_from_account, saved_to_account
    
    def get_balance(self, account_id: str) -> float:
        """
        Get current balance from latest version.
        
        Args:
            account_id: Account entity_id
            
        Returns:
            Current account balance
            
        Raises:
            AccountNotFoundException: If account doesn't exist
        """
        account = self.account_repo.get_latest(account_id)
        if not account:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        return account.balance
    
    def get_versions(self, account_id: str) -> List[Account]:
        """
        Get full version history for account.
        
        Args:
            account_id: Account entity_id
            
        Returns:
            List of all Account versions ordered by version number
            
        Raises:
            AccountNotFoundException: If account doesn't exist
        """
        versions = self.account_repo.get_versions(account_id)
        if not versions:
            raise AccountNotFoundException(f"Account {account_id} not found")
        
        return versions
