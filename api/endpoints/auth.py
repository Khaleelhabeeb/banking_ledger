from fastapi import APIRouter, Depends, HTTPException, status
from datetime import timedelta
from models.user import User
from services.user_service import UserService
from schemas.user_schema import LoginRequest, TokenResponse, UserResponse, UserCreate
from core.auth import create_access_token
from core.security import get_current_user
from core.exceptions import UnauthorizedException
from dependencies import get_user_service
from config import settings


router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    request: UserCreate,
    user_service: UserService = Depends(get_user_service)
):
    """
    Register a new user account.
    
    Args:
        request: User registration data (username, email, password)
        user_service: UserService dependency
        
    Returns:
        Created user information
        
    Raises:
        HTTPException: 400 if username or email already exists
    """
    try:
        # Create new user
        user = user_service.create_user(
            username=request.username,
            email=request.email,
            password=request.password
        )
        
        return UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            created_at=user.created_at,
            is_active=user.is_active
        )
        
    except Exception as e:
        # Handle duplicate username/email errors
        error_msg = str(e).lower()
        if "unique" in error_msg or "duplicate" in error_msg:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username or email already exists"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create user: {str(e)}"
        )


@router.post("/login", response_model=TokenResponse)
def login(
    request: LoginRequest,
    user_service: UserService = Depends(get_user_service)
):
    """
    Authenticate user and return JWT token.
    
    Args:
        request: Login credentials (username and password)
        user_service: UserService dependency
        
    Returns:
        JWT access token
        
    Raises:
        HTTPException: 401 if credentials are invalid
    """
    try:
        # Authenticate user
        user = user_service.authenticate(request.username, request.password)
        
        # Create access token
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.id},
            expires_delta=access_token_expires
        )
        
        return TokenResponse(
            access_token=access_token,
            token_type="bearer"
        )
        
    except UnauthorizedException as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )


@router.get("/me", response_model=UserResponse)
def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """
    Get current authenticated user information.
    
    Args:
        current_user: Authenticated user from JWT token
        
    Returns:
        Current user information
    """
    return UserResponse(
        id=current_user.id,
        username=current_user.username,
        email=current_user.email,
        created_at=current_user.created_at,
        is_active=current_user.is_active
    )
