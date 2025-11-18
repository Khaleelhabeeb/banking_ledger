from typing import Optional
from sqlalchemy.orm import Session
from models.user import User


class UserRepository:
    """
    Repository for User model.
    Provides methods for persisting and querying user data.
    """
    
    def __init__(self, db: Session):
        """
        Initialize UserRepository with database session.
        
        Args:
            db: SQLAlchemy database session
        """
        self.db = db
    
    def save(self, user: User) -> User:
        """
        Persist user to database using raw SQL.
        
        Args:
            user: User instance to save
            
        Returns:
            Saved User instance
        """
        from sqlalchemy import text
        
        query = text("""
            INSERT INTO users (id, username, email, hashed_password, created_at, is_active)
            VALUES (:id, :username, :email, :hashed_password, :created_at, :is_active)
            RETURNING id, username, email, hashed_password, created_at, is_active
        """)
        
        result = self.db.execute(query, {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "hashed_password": user.hashed_password,
            "created_at": user.created_at,
            "is_active": user.is_active
        })
        
        self.db.commit()
        return user
    
    def get_by_id(self, user_id: str) -> Optional[User]:
        """
        Fetch user by ID using raw SQL.
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            User instance or None if not found
        """
        from sqlalchemy import text
        
        query = text("""
            SELECT id, username, email, hashed_password, created_at, is_active
            FROM users
            WHERE id = :user_id
        """)
        
        result = self.db.execute(query, {"user_id": user_id}).fetchone()
        
        if not result:
            return None
        
        return User(
            id=str(result[0]),
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            created_at=result[4],
            is_active=result[5]
        )
    
    def get_by_username(self, username: str) -> Optional[User]:
        """
        Fetch user by username for authentication using raw SQL.
        
        Args:
            username: Username to search for
            
        Returns:
            User instance or None if not found
        """
        from sqlalchemy import text
        
        query = text("""
            SELECT id, username, email, hashed_password, created_at, is_active
            FROM users
            WHERE username = :username
        """)
        
        result = self.db.execute(query, {"username": username}).fetchone()
        
        if not result:
            return None
        
        return User(
            id=str(result[0]),
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            created_at=result[4],
            is_active=result[5]
        )
    
    def get_by_email(self, email: str) -> Optional[User]:
        """
        Fetch user by email for user lookup using raw SQL.
        
        Args:
            email: Email address to search for
            
        Returns:
            User instance or None if not found
        """
        from sqlalchemy import text
        
        query = text("""
            SELECT id, username, email, hashed_password, created_at, is_active
            FROM users
            WHERE email = :email
        """)
        
        result = self.db.execute(query, {"email": email}).fetchone()
        
        if not result:
            return None
        
        return User(
            id=str(result[0]),
            username=result[1],
            email=result[2],
            hashed_password=result[3],
            created_at=result[4],
            is_active=result[5]
        )
