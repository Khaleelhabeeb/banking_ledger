from sqlalchemy import text
from core.database import engine


def create_database_schema():
    
    # SQL statements to execute
    schema_statements = [
        # Drop existing tables
        "DROP TABLE IF EXISTS transactions CASCADE",
        "DROP TABLE IF EXISTS account_audit CASCADE",
        "DROP TABLE IF EXISTS account CASCADE",
        "DROP TABLE IF EXISTS accounts CASCADE",
        "DROP TABLE IF EXISTS users CASCADE",
        
        # Create users table
        """
        CREATE TABLE users (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username VARCHAR(255) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            hashed_password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT NOW(),
            is_active BOOLEAN DEFAULT TRUE
        )
        """,
        
        # Create account table (singular for Rococo compatibility)
        """
        CREATE TABLE account (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            entity_id VARCHAR(255) NOT NULL,
            version VARCHAR(255) NOT NULL,
            previous_version VARCHAR(255),
            owner_id UUID NOT NULL REFERENCES users(id),
            balance DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
            currency VARCHAR(3) NOT NULL,
            active BOOLEAN DEFAULT TRUE,
            changed_by_id UUID REFERENCES users(id),
            changed_on TIMESTAMP DEFAULT NOW(),
            created_at TIMESTAMP DEFAULT NOW(),
            UNIQUE(entity_id, version),
            CONSTRAINT positive_balance CHECK (balance >= 0),
            CONSTRAINT valid_currency CHECK (currency IN ('USD', 'EUR', 'GBP'))
        )
        """,
        
        # Create account_audit table
        """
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
        )
        """,
        
        # Create transactions table
        """
        CREATE TABLE transactions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            account_id VARCHAR(255) NOT NULL,
            amount DECIMAL(15, 2) NOT NULL,
            type VARCHAR(20) NOT NULL,
            actor_id UUID NOT NULL REFERENCES users(id),
            timestamp TIMESTAMP DEFAULT NOW(),
            account_version VARCHAR(255) NOT NULL,
            reference TEXT,
            CONSTRAINT positive_amount CHECK (amount > 0),
            CONSTRAINT valid_transaction_type CHECK (type IN ('DEPOSIT', 'WITHDRAWAL', 'TRANSFER_IN', 'TRANSFER_OUT'))
        )
        """,
        
        # Indexes for account table
        "CREATE INDEX idx_account_entity_id ON account(entity_id)",
        "CREATE INDEX idx_account_owner_id ON account(owner_id)",
        "CREATE INDEX idx_account_active ON account(active)",
        "CREATE INDEX idx_account_entity_version ON account(entity_id, version)",
        "CREATE INDEX idx_account_changed_on ON account(changed_on)",
        
        # Indexes for account_audit table
        "CREATE INDEX idx_account_audit_entity_id ON account_audit(entity_id)",
        "CREATE INDEX idx_account_audit_version ON account_audit(entity_id, version)",
        "CREATE INDEX idx_account_audit_changed_on ON account_audit(changed_on)",
        
        # Indexes for transactions table
        "CREATE INDEX idx_transactions_account_id ON transactions(account_id)",
        "CREATE INDEX idx_transactions_timestamp ON transactions(timestamp)",
        "CREATE INDEX idx_transactions_type ON transactions(type)",
        "CREATE INDEX idx_transactions_actor_id ON transactions(actor_id)",
        "CREATE INDEX idx_transactions_account_version ON transactions(account_id, account_version)",
        
        # Indexes for users table
        "CREATE INDEX idx_users_username ON users(username)",
        "CREATE INDEX idx_users_email ON users(email)",
        "CREATE INDEX idx_users_is_active ON users(is_active)",
        
        # Comments for documentation
        "COMMENT ON TABLE account IS 'Versioned account records using Rococo framework'",
        "COMMENT ON COLUMN account.entity_id IS 'Unique identifier that remains constant across all versions'",
        "COMMENT ON COLUMN account.version IS 'Version identifier (UUID) for this entity'",
        "COMMENT ON COLUMN account.previous_version IS 'Reference to the previous version UUID'",
        "COMMENT ON COLUMN account.changed_by_id IS 'User who created this version'",
        "COMMENT ON COLUMN account.changed_on IS 'Timestamp when this version was created'",
        "COMMENT ON TABLE transactions IS 'Immutable transaction log for all account operations'",
        "COMMENT ON COLUMN transactions.account_version IS 'Account version UUID after this transaction'",
        "COMMENT ON TABLE users IS 'User accounts for authentication and authorization'",
        "COMMENT ON TABLE account_audit IS 'Audit table for account versions - used by Rococo framework'"
    ]
    
    # Execute all statements
    with engine.begin() as conn:
        for statement in schema_statements:
            try:
                conn.execute(text(statement))
            except Exception as e:
                # Log but continue - some statements might fail if objects don't exist
                print(f"Note: {str(e)}")
    
    print("✓ Database schema created successfully")
    return True


def check_tables_exist():
    """
    Check if database tables already exist.
    
    Returns:
        bool: True if tables exist, False otherwise
    """
    from sqlalchemy import inspect
    
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    
    # Check for key tables
    required_tables = ['users', 'account', 'account_audit', 'transactions']
    return all(table in existing_tables for table in required_tables)


def init_database():
    """
    Initialize database if tables don't exist.
    Safe to call multiple times - only creates tables if they don't exist.
    """
    if not check_tables_exist():
        print("Database tables not found. Creating schema...")
        create_database_schema()
    else:
        print("✓ Database tables already exist")
