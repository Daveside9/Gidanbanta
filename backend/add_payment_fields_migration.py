#!/usr/bin/env python3
"""
Database Migration: Add Payment Fields
This script adds the reference field to the transactions table
"""
import sqlite3
import os
from app.core.database import SessionLocal
from sqlalchemy import text

def add_payment_fields():
    """Add payment fields to transactions table"""
    print("🔄 Starting payment fields migration...")
    
    # Get database session
    db = SessionLocal()
    
    try:
        # Check if reference column exists
        result = db.execute(text("PRAGMA table_info(transactions)")).fetchall()
        columns = [row[1] for row in result]
        
        if 'reference' in columns:
            print("✅ Reference column already exists")
            return
        
        print("📋 Adding reference column to transactions table...")
        
        # Add reference column
        db.execute(text("ALTER TABLE transactions ADD COLUMN reference VARCHAR"))
        
        # Create index on reference column
        db.execute(text("CREATE INDEX ix_transactions_reference ON transactions (reference)"))
        
        # Commit the changes
        db.commit()
        
        print("✅ Successfully added reference column to transactions table")
        print("📊 Migration completed successfully!")
        
        # Verify the change
        result = db.execute(text("PRAGMA table_info(transactions)")).fetchall()
        columns = [row[1] for row in result]
        print(f"📋 Current columns: {', '.join(columns)}")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    add_payment_fields()