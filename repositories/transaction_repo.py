from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text
from models.transaction import Transaction, TransactionType


class TransactionRepository:
    """
    Repository for Transaction model.
    Provides methods for persisting and querying transaction logs.
    """
    
    def __init__(self, db: Session):
        """
        Initialize TransactionRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def save(self, transaction: Transaction) -> Transaction:
        """
        Persist transaction record to database using raw SQL.
        
        Args:
            transaction: Transaction instance to save
            
        Returns:
            Saved Transaction instance
        """
        query = text("""
            INSERT INTO transactions (id, account_id, amount, type, actor_id, timestamp, account_version, reference)
            VALUES (:id, :account_id, :amount, :type, :actor_id, :timestamp, :account_version, :reference)
            RETURNING id
        """)
        
        self.db.execute(query, {
            "id": transaction.id,
            "account_id": transaction.account_id,
            "amount": transaction.amount,
            "type": transaction.type.value,
            "actor_id": transaction.actor_id,
            "timestamp": transaction.timestamp,
            "account_version": transaction.account_version,
            "reference": transaction.reference
        })
        
        self.db.commit()
        return transaction
    
    def get_by_account(
        self,
        account_id: str,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        transaction_type: Optional[TransactionType] = None,
        actor_id: Optional[str] = None
    ) -> List[Transaction]:
        """
        Fetch transactions by account with optional filters using raw SQL.
        Results are ordered by timestamp descending.
        
        Args:
            account_id: Account entity_id to filter by
            start_date: Optional start date filter (inclusive)
            end_date: Optional end date filter (inclusive)
            transaction_type: Optional transaction type filter
            actor_id: Optional actor ID filter
            
        Returns:
            List of Transaction instances matching filters, ordered by timestamp desc
        """
        conditions = ["account_id = :account_id"]
        params = {"account_id": account_id}
        
        if start_date:
            conditions.append("timestamp >= :start_date")
            params["start_date"] = start_date
        
        if end_date:
            conditions.append("timestamp <= :end_date")
            params["end_date"] = end_date
        
        if transaction_type:
            conditions.append("type = :type")
            params["type"] = transaction_type.value
        
        if actor_id:
            conditions.append("actor_id = :actor_id")
            params["actor_id"] = actor_id
        
        where_clause = " AND ".join(conditions)
        query = text(f"""
            SELECT id, account_id, amount, type, actor_id, timestamp, account_version, reference
            FROM transactions
            WHERE {where_clause}
            ORDER BY timestamp DESC
        """)
        
        results = self.db.execute(query, params).fetchall()
        
        return [
            Transaction(
                id=str(row[0]),
                account_id=row[1],
                amount=float(row[2]),
                type=TransactionType(row[3]),
                actor_id=str(row[4]),
                timestamp=row[5],
                account_version=row[6],
                reference=row[7]
            )
            for row in results
        ]
    
    def get_by_id(self, transaction_id: str) -> Optional[Transaction]:
        """
        Fetch single transaction by ID using raw SQL.
        
        Args:
            transaction_id: Unique transaction identifier
            
        Returns:
            Transaction instance or None if not found
        """
        query = text("""
            SELECT id, account_id, amount, type, actor_id, timestamp, account_version, reference
            FROM transactions
            WHERE id = :transaction_id
        """)
        
        result = self.db.execute(query, {"transaction_id": transaction_id}).fetchone()
        
        if not result:
            return None
        
        return Transaction(
            id=str(result[0]),
            account_id=result[1],
            amount=float(result[2]),
            type=TransactionType(result[3]),
            actor_id=str(result[4]),
            timestamp=result[5],
            account_version=result[6],
            reference=result[7]
        )
