#!/usr/bin/env python3
"""
Database initialization script for Banking System.
Creates database schema using Python code (no SQL files needed).
"""
import sys
from core.schema import create_database_schema, check_tables_exist


def init_database():
    """Initialize the database with schema from Python code"""
    try:
        print("Connecting to database...")
        
        # Check if tables already exist
        if check_tables_exist():
            print("⚠ Warning: Database tables already exist!")
            response = input("Do you want to recreate them? This will DELETE all data! (yes/no): ")
            if response.lower() != 'yes':
                print("Aborted.")
                return False
        
        # Create schema
        print("Creating database schema...")
        create_database_schema()
        
        print("✓ Database schema created successfully!")
        print("✓ Tables created: users, account, account_audit, transactions")
        print("✓ Indexes created for optimal query performance")
        
        return True
        
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        return False


def verify_tables():
    """Verify that all tables were created successfully"""
    try:
        from sqlalchemy import inspect
        from core.database import engine
        
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        expected_tables = ['users', 'account', 'account_audit', 'transactions']
        
        print("\nVerifying tables...")
        for table in expected_tables:
            if table in tables:
                print(f"  ✓ {table}")
            else:
                print(f"  ✗ {table} (missing)")
        
        return set(expected_tables).issubset(set(tables))
        
    except Exception as e:
        print(f"✗ Verification error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("Banking System - Database Initialization")
    print("=" * 60)
    print()
    
    success = init_database()
    
    if success:
        verify_tables()
        print()
        print("=" * 60)
        print("Database initialization complete!")
        print("=" * 60)
        sys.exit(0)
    else:
        print()
        print("=" * 60)
        print("Database initialization failed!")
        print("=" * 60)
        sys.exit(1)
