from typing import Optional
from datetime import datetime
from passlib.context import CryptContext
import uuid


# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Hash a plain text password using bcrypt.
    Bcrypt has a 72-byte limit, so we truncate if necessary.
    
    Args:
        password: Plain text password
        
    Returns:
        Hashed password string
    """
    # Bcrypt has a 72-byte limit
    if len(password.encode('utf-8')) > 72:
        password = password[:72]
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.
    
    Args:
        plain_password: Plain text password to verify
        hashed_password: Hashed password to compare against
        
    Returns:
        True if password matches, False otherwise
    """
    return pwd_context.verify(plain_password, hashed_password)


class User:
    """
    User model for authentication and authorization.
    """
    
    def __init__(
        self,
        username: str,
        email: str,
        hashed_password: str,
        id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        is_active: bool = True
    ):
        self.id = id or str(uuid.uuid4())
        self.username = username
        self.email = email
        self.hashed_password = hashed_password
        self.created_at = created_at or datetime.utcnow()
        self.is_active = is_active
    
    @classmethod
    def create(
        cls,
        username: str,
        email: str,
        password: str,
        id: Optional[str] = None
    ) -> 'User':
        """
        Create a new user with hashed password.
        
        Args:
            username: Username for the user
            email: Email address
            password: Plain text password (will be hashed)
            id: Optional user ID
            
        Returns:
            New User instance with hashed password
        """
        hashed_password = hash_password(password)
        return cls(
            id=id,
            username=username,
            email=email,
            hashed_password=hashed_password
        )
    
    def verify_password(self, password: str) -> bool:
        """
        Verify a password against this user's hashed password.
        
        Args:
            password: Plain text password to verify
            
        Returns:
            True if password matches, False otherwise
        """
        return verify_password(password, self.hashed_password)
    
    def to_dict(self, include_password: bool = False) -> dict:
        """
        Serialize user to dictionary.
        
        Args:
            include_password: Whether to include hashed password (default: False)
            
        Returns:
            Dictionary representation of the user
        """
        data = {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "is_active": self.is_active
        }
        
        if include_password:
            data["hashed_password"] = self.hashed_password
        
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> 'User':
        """
        Deserialize user from dictionary.
        
        Args:
            data: Dictionary containing user data
            
        Returns:
            User instance
        """
        # Handle datetime deserialization
        if data.get("created_at") and isinstance(data["created_at"], str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        
        return cls(**data)
    
    def __repr__(self) -> str:
        return f"User(id={self.id}, username={self.username}, email={self.email})"
