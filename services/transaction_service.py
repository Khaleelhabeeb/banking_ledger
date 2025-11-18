from typing import List, Optional
from datetime import datetime
from repositories.transaction_repo import TransactionRepository
from core.messaging import MessagePublisher
from models.transaction import Transaction, TransactionType


class TransactionService:
    """
    Service layer for transaction operations.
    Handles transaction logging and retrieval with filtering capabilities.
    """
    
    def __init__(
        self,
        transaction_repo: TransactionRepository,
        message_publisher: Optional[MessagePublisher] = None
    ):
        """
        Initialize TransactionService with dependencies.
        
        Args:
            transaction_repo: Repository for transaction persistence
            message_publisher: Optional publisher for event notifications
        """
        self.transaction_repo = transaction_repo
        self.message_publisher = message_publisher
    
    def log_transaction(
        self,
        account_id: str,
        amount: float,
        transaction_type: TransactionType,
        actor_id: str,
        account_version: str,
        reference: Optional[str] = None
    ) -> Transaction:
        """
        Create and persist transaction record.
        
        Args:
            account_id: Account entity_id
            amount: Transaction amount
            transaction_type: Type of transaction
            actor_id: ID of user performing transaction
            account_version: Version of account after transaction
            reference: Optional reference ID (e.g., for transfers)
            
        Returns:
            Created Transaction instance
        """
        # Create transaction
        transaction = Transaction(
            account_id=account_id,
            amount=amount,
            type=transaction_type,
            actor_id=actor_id,
            account_version=account_version,
            reference=reference
        )
        
        # Save transaction
        saved_transaction = self.transaction_repo.save(transaction)
        
        # Publish event if publisher is available
        if self.message_publisher:
            self.message_publisher.publish_transaction_created(saved_transaction)
        
        return saved_transaction
    
    def get_transactions(
        self,
        account_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        transaction_type: Optional[TransactionType] = None,
        actor_id: Optional[str] = None
    ) -> List[Transaction]:
        """
        Fetch transactions with optional filters.
        
        Args:
            account_id: Account entity_id to filter by
            start_date: Optional start date filter (inclusive)
            end_date: Optional end date filter (inclusive)
            transaction_type: Optional transaction type filter
            actor_id: Optional actor ID filter
            
        Returns:
            List of Transaction instances matching filters, ordered by timestamp desc
        """
        return self.transaction_repo.get_by_account(
            account_id=account_id,
            start_date=start_date,
            end_date=end_date,
            transaction_type=transaction_type,
            actor_id=actor_id
        )
