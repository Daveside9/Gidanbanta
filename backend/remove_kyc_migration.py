#!/usr/bin/env python3
"""
Database Migration: Remove KYC Column
This script removes the kyc_status column from the users table
"""
import sqlite3
import os
from app.core.database import SessionLocal
from sqlalchemy import text

def remove_kyc_column():
    """Remove KYC column from users table"""
    print("🔄 Starting KYC removal migration...")
    
    # Get database session
    db = SessionLocal()
    
    try:
        # Check if kyc_status column exists
        result = db.execute(text("PRAGMA table_info(users)")).fetchall()
        columns = [row[1] for row in result]
        
        if 'kyc_status' not in columns:
            print("✅ KYC column already removed or doesn't exist")
            return
        
        print("📋 Found KYC column, proceeding with removal...")
        
        # SQLite doesn't support DROP COLUMN directly, so we need to recreate the table
        # First, create a backup of the current table
        db.execute(text("""
            CREATE TABLE users_backup AS 
            SELECT id, email, username, hashed_password, full_name, date_of_birth, 
                   phone_number, role, is_active, is_banned, created_at, updated_at, last_login
            FROM users
        """))
        
        # Drop the original table
        db.execute(text("DROP TABLE users"))
        
        # Recreate the table without kyc_status
        db.execute(text("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                email VARCHAR UNIQUE NOT NULL,
                username VARCHAR UNIQUE NOT NULL,
                hashed_password VARCHAR NOT NULL,
                full_name VARCHAR,
                date_of_birth DATE NOT NULL,
                phone_number VARCHAR,
                role VARCHAR NOT NULL DEFAULT 'user',
                is_active BOOLEAN DEFAULT 1,
                is_banned BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                last_login DATETIME
            )
        """))
        
        # Create indexes
        db.execute(text("CREATE INDEX ix_users_id ON users (id)"))
        db.execute(text("CREATE UNIQUE INDEX ix_users_email ON users (email)"))
        db.execute(text("CREATE UNIQUE INDEX ix_users_username ON users (username)"))
        
        # Copy data back from backup
        db.execute(text("""
            INSERT INTO users (id, email, username, hashed_password, full_name, date_of_birth, 
                              phone_number, role, is_active, is_banned, created_at, updated_at, last_login)
            SELECT id, email, username, hashed_password, full_name, date_of_birth, 
                   phone_number, role, is_active, is_banned, created_at, updated_at, last_login
            FROM users_backup
        """))
        
        # Drop the backup table
        db.execute(text("DROP TABLE users_backup"))
        
        # Commit the changes
        db.commit()
        
        print("✅ Successfully removed KYC column from users table")
        print("📊 Migration completed successfully!")
        
        # Verify the change
        result = db.execute(text("PRAGMA table_info(users)")).fetchall()
        columns = [row[1] for row in result]
        print(f"📋 Current columns: {', '.join(columns)}")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    remove_kyc_column()