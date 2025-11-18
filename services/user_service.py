from typing import Optional
from repositories.user_repo import UserRepository
from models.user import User
from core.exceptions import UnauthorizedException


class UserService:
    """
    Service layer for user operations.
    Handles user authentication, creation, and retrieval.
    """
    
    def __init__(self, user_repo: UserRepository):
        """
        Initialize UserService with dependencies.
        
        Args:
            user_repo: Repository for user persistence
        """
        self.user_repo = user_repo
    
    def authenticate(self, username: str, password: str) -> User:
        """
        Verify username and password.
        
        Args:
            username: Username to authenticate
            password: Plain text password to verify
            
        Returns:
            Authenticated User instance
            
        Raises:
            UnauthorizedException: If credentials are invalid or user is inactive
        """
        # Get user by username
        user = self.user_repo.get_by_username(username)
        
        if not user:
            raise UnauthorizedException("Invalid username or password")
        
        # Verify password
        if not user.verify_password(password):
            raise UnauthorizedException("Invalid username or password")
        
        # Check if user is active
        if not user.is_active:
            raise UnauthorizedException("User account is inactive")
        
        return user
    
    def create_user(
        self,
        username: str,
        email: str,
        password: str
    ) -> User:
        """
        Create new user with password hashing.
        
        Args:
            username: Username for the new user
            email: Email address for the new user
            password: Plain text password (will be hashed)
            
        Returns:
            Created User instance
        """
        # Create user with hashed password
        user = User.create(
            username=username,
            email=email,
            password=password
        )
        
        # Save user
        saved_user = self.user_repo.save(user)
        
        return saved_user
    
    def get_user(self, user_id: str) -> Optional[User]:
        """
        Fetch user by ID.
        
        Args:
            user_id: Unique user identifier
            
        Returns:
            User instance or None if not found
        """
        return self.user_repo.get_by_id(user_id)
