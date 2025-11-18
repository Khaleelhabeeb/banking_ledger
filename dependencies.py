"""
Dependency injection configuration for FastAPI.
Provides factory functions for services, repositories, and utilities.
"""
from functools import lru_cache
from typing import Generator
from sqlalchemy.orm import Session
from fastapi import Depends
from core.database import get_db
from core.rabbitmq import get_rabbitmq_connection, RabbitMQConnection
from core.messaging import MessagePublisher
from repositories.user_repo import UserRepository
from repositories.account_repo import AccountRepository
from repositories.transaction_repo import TransactionRepository
from services.user_service import UserService
from services.account_service import AccountService
from services.transaction_service import TransactionService
from config import settings


@lru_cache()
def get_settings():
    """
    Get cached settings instance.
    
    Returns:
        Settings instance
    """
    return settings


def get_db_connection() -> Generator[Session, None, None]:
    """
    Get database connection dependency.
    Provides a database session and ensures it's closed after use.
    
    Yields:
        SQLAlchemy Session
    """
    db = None
    try:
        db_gen = get_db()
        db = next(db_gen)
        yield db
    finally:
        if db:
            try:
                next(db_gen)
            except StopIteration:
                pass


def get_message_broker() -> RabbitMQConnection:
    """
    Get RabbitMQ connection dependency.
    
    Returns:
        RabbitMQConnection instance
    """
    return get_rabbitmq_connection()


def get_user_repository(db: Session = Depends(get_db_connection)) -> UserRepository:
    """
    Get UserRepository instance.
    
    Args:
        db: Database session dependency
        
    Returns:
        UserRepository instance
    """
    return UserRepository(db)


def get_account_repository(db: Session = Depends(get_db_connection)) -> AccountRepository:
    """
    Get AccountRepository instance.
    
    Args:
        db: Database session dependency
        
    Returns:
        AccountRepository instance
    """
    return AccountRepository(db)


def get_transaction_repository(db: Session = Depends(get_db_connection)) -> TransactionRepository:
    """
    Get TransactionRepository instance.
    
    Args:
        db: Database session dependency
        
    Returns:
        TransactionRepository instance
    """
    return TransactionRepository(db)


def get_message_publisher() -> MessagePublisher:
    """
    Get MessagePublisher instance.
    
    Returns:
        MessagePublisher instance
    """
    return MessagePublisher()


def get_user_service(
    user_repo: UserRepository = Depends(get_user_repository)
) -> UserService:
    """
    Get UserService instance.
    
    Args:
        user_repo: UserRepository dependency
        
    Returns:
        UserService instance
    """
    return UserService(user_repo)


def get_transaction_service(
    transaction_repo: TransactionRepository = Depends(get_transaction_repository),
    message_publisher: MessagePublisher = Depends(get_message_publisher)
) -> TransactionService:
    """
    Get TransactionService instance.
    
    Args:
        transaction_repo: TransactionRepository dependency
        message_publisher: MessagePublisher dependency
        
    Returns:
        TransactionService instance
    """
    return TransactionService(transaction_repo, message_publisher)


def get_account_service(
    account_repo: AccountRepository = Depends(get_account_repository),
    transaction_service: TransactionService = Depends(get_transaction_service),
    message_publisher: MessagePublisher = Depends(get_message_publisher)
) -> AccountService:
    """
    Get AccountService instance.
    
    Args:
        account_repo: AccountRepository dependency
        transaction_service: TransactionService dependency
        message_publisher: MessagePublisher dependency
        
    Returns:
        AccountService instance
    """
    return AccountService(account_repo, transaction_service, message_publisher)
