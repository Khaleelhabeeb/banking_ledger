from typing import Optional, List
from datetime import datetime
from sqlalchemy.orm import Session
from rococo.repositories import BaseRepository
from rococo.data import PostgreSQLAdapter
from rococo.messaging.base import MessageAdapter
from models.account import Account
from config import settings
import uuid


# Simple message adapter for Rococo (no-op for now)
class NoOpMessageAdapter(MessageAdapter):
    """No-op message adapter for Rococo."""
    
    def publish(self, message: dict, routing_key: str = None):
        """No-op publish."""
        pass
    
    def close(self):
        """No-op close."""
        pass


class AccountRepository:
    """
    Repository for Account model using Rococo versioning framework.
    Provides methods for persisting and retrieving versioned account data.
    """
    
    def __init__(self, db: Session):
        """
        Initialize AccountRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
        
        # Parse DATABASE_URL to get connection params
        db_url = settings.DATABASE_URL
        # Format: postgresql://user:password@host:port/database
        if "?" in db_url:
            db_url = db_url.split("?")[0]  # Remove query params
        
        parts = db_url.replace("postgresql://", "").split("@")
        user_pass = parts[0].split(":")
        host_port_db = parts[1].split("/")
        host_port = host_port_db[0].split(":")
        
        # Create PostgreSQL adapter for Rococo
        self.adapter = PostgreSQLAdapter(
            host=host_port[0],
            port=int(host_port[1]) if len(host_port) > 1 else 5432,
            user=user_pass[0],
            password=user_pass[1] if len(user_pass) > 1 else "",
            database=host_port_db[1]
        )
        
        # Create message adapter
        self.message_adapter = NoOpMessageAdapter()
        
        # Create Rococo repository
        self.repo = BaseRepository(
            adapter=self.adapter,
            model=Account,
            message_adapter=self.message_adapter,
            queue_name="account_events"
        )
    
    def save(self, account: Account) -> Account:
        """
        Persist new account version to database.
        
        Args:
            account: Account instance to save
            
        Returns:
            Saved Account instance
        """
        return self.repo.save(account)
    
    def get_latest(self, entity_id: str) -> Optional[Account]:
        """
        Retrieve current active version by entity_id using SQL.
        
        Args:
            entity_id: Unique account identifier
            
        Returns:
            Latest active Account version or None if not found
        """
        from sqlalchemy import text
        from models.account import Currency
        
        query = text("""
            SELECT entity_id, version, previous_version, owner_id, 
                   balance, currency, active, changed_by_id, changed_on
            FROM account
            WHERE entity_id = :entity_id AND active = true
            ORDER BY changed_on DESC
            LIMIT 1
        """)
        
        result = self.db.execute(query, {"entity_id": entity_id})
        row = result.fetchone()
        
        if not row:
            return None
        
        return Account(
            entity_id=str(row[0]),
            version=str(row[1]),
            previous_version=str(row[2]) if row[2] else None,
            owner_id=str(row[3]),
            balance=float(row[4]),
            currency=Currency(row[5]),
            active=row[6],
            changed_by_id=str(row[7]) if row[7] else None,
            changed_on=row[8]
        )
    
    def get_versions(self, entity_id: str) -> List[Account]:
        """
        Retrieve all versions by entity_id using SQL query.
        
        Args:
            entity_id: Unique account identifier
            
        Returns:
            List of all Account versions ordered by changed_on
        """
        from sqlalchemy import text
        from models.account import Currency
        
        query = text("""
            SELECT entity_id, version, previous_version, owner_id, 
                   balance, currency, active, changed_by_id, changed_on
            FROM account
            WHERE entity_id = :entity_id
            ORDER BY changed_on ASC
        """)
        
        result = self.db.execute(query, {"entity_id": entity_id})
        accounts = []
        
        for row in result:
            account = Account(
                entity_id=str(row[0]),
                version=str(row[1]),
                previous_version=str(row[2]) if row[2] else None,
                owner_id=str(row[3]),
                balance=float(row[4]),
                currency=Currency(row[5]),
                active=row[6],
                changed_by_id=str(row[7]) if row[7] else None,
                changed_on=row[8]
            )
            accounts.append(account)
        
        return accounts
    
    def get_by_version(self, entity_id: str, version: str) -> Optional[Account]:
        """
        Retrieve specific version by entity_id and version number using SQL.
        
        Args:
            entity_id: Unique account identifier
            version: Version identifier
            
        Returns:
            Specific Account version or None if not found
        """
        from sqlalchemy import text
        from models.account import Currency
        
        query = text("""
            SELECT entity_id, version, previous_version, owner_id, 
                   balance, currency, active, changed_by_id, changed_on
            FROM account
            WHERE entity_id = :entity_id AND version = :version
            LIMIT 1
        """)
        
        result = self.db.execute(query, {"entity_id": entity_id, "version": version})
        row = result.fetchone()
        
        if not row:
            return None
        
        return Account(
            entity_id=str(row[0]),
            version=str(row[1]),
            previous_version=str(row[2]) if row[2] else None,
            owner_id=str(row[3]),
            balance=float(row[4]),
            currency=Currency(row[5]),
            active=row[6],
            changed_by_id=str(row[7]) if row[7] else None,
            changed_on=row[8]
        )
    
    def soft_delete(self, entity_id: str, actor_id: str) -> Account:
        """
        Create new version with active=False for soft deletion.
        
        Args:
            entity_id: Unique account identifier
            actor_id: ID of user performing the deletion
            
        Returns:
            New Account version with active=False
            
        Raises:
            ValueError: If account not found
        """
        latest = self.get_latest(entity_id)
        if not latest:
            raise ValueError(f"Account with entity_id {entity_id} not found")
        
        # Create new version with active=False
        from dataclasses import replace
        import uuid
        
        deleted_version = replace(
            latest,
            active=False,
            changed_by_id=actor_id,
            changed_on=datetime.utcnow(),
            previous_version=latest.version,
            version=str(uuid.uuid4())
        )
        
        return self.save(deleted_version)
    
    def get_by_owner(self, owner_id: str) -> List[Account]:
        """
        Fetch all active accounts by owner_id.
        Since Rococo's get_many has compatibility issues, we query the database
        and reconstruct Account objects manually while still using Rococo for writes.
        
        Args:
            owner_id: ID of the account owner
            
        Returns:
            List of active Account instances owned by the user
        """
        from sqlalchemy import text
        from models.account import Currency
        
        # Query using SQLAlchemy (our DB session) to get latest versions per entity_id
        query = text("""
            SELECT DISTINCT ON (entity_id) 
                entity_id, version, previous_version, owner_id, 
                balance, currency, active, changed_by_id, changed_on
            FROM account
            WHERE owner_id = :owner_id AND active = true
            ORDER BY entity_id, changed_on DESC NULLS LAST
        """)
        
        result = self.db.execute(query, {"owner_id": owner_id})
        accounts = []
        
        for row in result:
            account = Account(
                entity_id=str(row[0]),
                version=str(row[1]),
                previous_version=str(row[2]) if row[2] else None,
                owner_id=str(row[3]),
                balance=float(row[4]),
                currency=Currency(row[5]),
                active=row[6],
                changed_by_id=str(row[7]) if row[7] else None,
                changed_on=row[8]
            )
            accounts.append(account)
        
        return accounts
