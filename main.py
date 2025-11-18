"""
Main FastAPI application entry point.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from config import settings
from api.endpoints import auth, accounts, transactions
from core.exceptions import (
    BankingException,
    InsufficientFundsException,
    AccountNotFoundException,
    AccountInactiveException,
    UnauthorizedException,
    InvalidAmountException
)
from core.database import engine, Base
from core.rabbitmq import get_rabbitmq_connection

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Banking System API...")
    
    try:
        # Check if tables exist, if not create them from schema.sql
        from sqlalchemy import inspect, text
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        
        if not existing_tables or 'users' not in existing_tables:
            logger.info("Database tables not found. Initializing schema...")
            from core.schema import create_database_schema
            create_database_schema()
            logger.info("✓ Database tables created successfully")
        else:
            logger.info("✓ Database tables already exist")
            
            # Rococo expects singular table names (Account -> account, not accounts)
            if 'accounts' in existing_tables and 'account' not in existing_tables:
                logger.info("Renaming 'accounts' to 'account' for Rococo compatibility...")
                with engine.begin() as conn:
                    conn.execute(text("ALTER TABLE accounts RENAME TO account"))
                    # Rename indexes
                    conn.execute(text("ALTER INDEX IF EXISTS idx_accounts_entity_id RENAME TO idx_account_entity_id"))
                    conn.execute(text("ALTER INDEX IF EXISTS idx_accounts_owner_id RENAME TO idx_account_owner_id"))
                    conn.execute(text("ALTER INDEX IF EXISTS idx_accounts_active RENAME TO idx_account_active"))
                    conn.execute(text("ALTER INDEX IF EXISTS idx_accounts_entity_version RENAME TO idx_account_entity_version"))
                    conn.execute(text("ALTER INDEX IF EXISTS idx_accounts_changed_on RENAME TO idx_account_changed_on"))
                logger.info("✓ Table renamed to 'account'")
            
            # Fix version column type for Rococo (needs VARCHAR/UUID, not INTEGER)
            if 'account' in existing_tables:
                logger.info("Checking version column type...")
                with engine.begin() as conn:
                    # Check current type
                    result = conn.execute(text("""
                        SELECT data_type FROM information_schema.columns 
                        WHERE table_name = 'account' AND column_name = 'version'
                    """))
                    row = result.fetchone()
                    if row and row[0] == 'integer':
                        logger.info("Converting version column from INTEGER to VARCHAR for Rococo...")
                        # Drop foreign key constraint first
                        conn.execute(text("ALTER TABLE account DROP CONSTRAINT IF EXISTS accounts_previous_version_id_fkey"))
                        # Change column types
                        conn.execute(text("ALTER TABLE account ALTER COLUMN version TYPE VARCHAR(255)"))
                        conn.execute(text("ALTER TABLE account ALTER COLUMN previous_version_id TYPE VARCHAR(255)"))
                        # Rename previous_version_id to previous_version (Rococo expects this name)
                        conn.execute(text("ALTER TABLE account RENAME COLUMN previous_version_id TO previous_version"))
                        # Note: We don't recreate the FK since Rococo doesn't need it
                        logger.info("✓ Version columns updated")
                    
                    # Check if we need to rename the column
                    result = conn.execute(text("""
                        SELECT column_name FROM information_schema.columns 
                        WHERE table_name = 'account' AND column_name = 'previous_version_id'
                    """))
                    if result.fetchone():
                        logger.info("Renaming previous_version_id to previous_version for Rococo...")
                        conn.execute(text("ALTER TABLE account DROP CONSTRAINT IF EXISTS accounts_previous_version_id_fkey"))
                        conn.execute(text("ALTER TABLE account RENAME COLUMN previous_version_id TO previous_version"))
                        logger.info("✓ Column renamed")
            
            # Check if account_audit table exists (needed for Rococo)
            if 'account_audit' not in existing_tables:
                logger.info("Creating account_audit table for Rococo versioning...")
                with engine.begin() as conn:
                    conn.execute(text("""
                        CREATE TABLE account_audit (
                            id UUID NOT NULL,
                            entity_id VARCHAR(255) NOT NULL,
                            version VARCHAR(255) NOT NULL,
                            previous_version VARCHAR(255),
                            owner_id UUID NOT NULL,
                            balance DECIMAL(15, 2) NOT NULL,
                            currency VARCHAR(3) NOT NULL,
                            active BOOLEAN NOT NULL,
                            changed_by_id UUID,
                            changed_on TIMESTAMP,
                            created_at TIMESTAMP,
                            PRIMARY KEY (id)
                        );
                        
                        CREATE INDEX idx_account_audit_entity_id ON account_audit(entity_id);
                        CREATE INDEX idx_account_audit_version ON account_audit(entity_id, version);
                        CREATE INDEX idx_account_audit_changed_on ON account_audit(changed_on);
                    """))
                logger.info("✓ account_audit table created")
            else:
                # Fix audit table version column if needed
                logger.info("Checking account_audit version column type...")
                with engine.begin() as conn:
                    result = conn.execute(text("""
                        SELECT data_type FROM information_schema.columns 
                        WHERE table_name = 'account_audit' AND column_name = 'version'
                    """))
                    row = result.fetchone()
                    if row and row[0] == 'integer':
                        logger.info("Converting audit table version column...")
                        conn.execute(text("ALTER TABLE account_audit ALTER COLUMN version TYPE VARCHAR(255)"))
                        conn.execute(text("ALTER TABLE account_audit ALTER COLUMN previous_version_id TYPE VARCHAR(255)"))
                        conn.execute(text("ALTER TABLE account_audit RENAME COLUMN previous_version_id TO previous_version"))
                        logger.info("✓ Audit table version columns updated")
                    
                    # Check if we need to rename the column
                    result = conn.execute(text("""
                        SELECT column_name FROM information_schema.columns 
                        WHERE table_name = 'account_audit' AND column_name = 'previous_version_id'
                    """))
                    if result.fetchone():
                        logger.info("Renaming audit table previous_version_id to previous_version...")
                        conn.execute(text("ALTER TABLE account_audit RENAME COLUMN previous_version_id TO previous_version"))
                        logger.info("✓ Audit column renamed")
        
        # Fix transactions table account_version column for Rococo
        if 'transactions' in existing_tables:
            logger.info("Checking transactions table account_version column...")
            with engine.begin() as conn:
                result = conn.execute(text("""
                    SELECT data_type FROM information_schema.columns 
                    WHERE table_name = 'transactions' AND column_name = 'account_version'
                """))
                row = result.fetchone()
                if row and row[0] == 'integer':
                    logger.info("Converting account_version from INTEGER to VARCHAR...")
                    conn.execute(text("ALTER TABLE transactions ALTER COLUMN account_version TYPE VARCHAR(255)"))
                    logger.info("✓ Transactions table updated")
        
        # Initialize RabbitMQ connection and exchange
        logger.info("Connecting to RabbitMQ...")
        get_rabbitmq_connection()
        logger.info("✓ RabbitMQ connection established")
        
        logger.info("✓ Application startup complete")
        
    except Exception as e:
        logger.error(f"✗ Startup failed: {e}")
        raise
    
    yield
    
    logger.info("Shutting down Banking System API...")



app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Banking System API with Rococo versioning",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router, prefix=settings.API_V1_PREFIX)
app.include_router(accounts.router, prefix=settings.API_V1_PREFIX)
app.include_router(transactions.router, prefix=settings.API_V1_PREFIX)


@app.get("/")
def root():
    return {
        "message": "Banking System API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}



@app.exception_handler(AccountNotFoundException)
async def account_not_found_handler(request: Request, exc: AccountNotFoundException):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)}
    )


@app.exception_handler(InsufficientFundsException)
async def insufficient_funds_handler(request: Request, exc: InsufficientFundsException):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


@app.exception_handler(AccountInactiveException)
async def account_inactive_handler(request: Request, exc: AccountInactiveException):
    return JSONResponse(
        status_code=status.HTTP_410_GONE,
        content={"detail": str(exc)}
    )


@app.exception_handler(UnauthorizedException)
async def unauthorized_handler(request: Request, exc: UnauthorizedException):
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": str(exc)},
        headers={"WWW-Authenticate": "Bearer"}
    )


@app.exception_handler(InvalidAmountException)
async def invalid_amount_handler(request: Request, exc: InvalidAmountException):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


@app.exception_handler(BankingException)
async def banking_exception_handler(request: Request, exc: BankingException):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    if settings.DEBUG:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": f"Internal server error: {str(exc)}"}
        )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"}
    )
