"""
Create streaming room tables
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text
from app.core.config import settings

# Create engine
engine = create_engine(settings.DATABASE_URL)

def create_streaming_tables():
    """Create streaming room tables"""
    
    # SQL to create streaming_rooms table
    streaming_rooms_sql = """
    CREATE TABLE IF NOT EXISTS streaming_rooms (
        id INTEGER PRIMARY KEY,
        match_id INTEGER NOT NULL,
        room_number INTEGER NOT NULL DEFAULT 1,
        name VARCHAR NOT NULL,
        max_capacity INTEGER NOT NULL DEFAULT 50,
        current_users INTEGER NOT NULL DEFAULT 0,
        is_full BOOLEAN NOT NULL DEFAULT 0,
        is_active BOOLEAN NOT NULL DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (match_id) REFERENCES matches (id),
        UNIQUE (match_id, room_number)
    );
    """
    
    # SQL to create streaming_room_sessions table
    streaming_sessions_sql = """
    CREATE TABLE IF NOT EXISTS streaming_room_sessions (
        id INTEGER PRIMARY KEY,
        room_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        socket_id VARCHAR,
        is_active BOOLEAN NOT NULL DEFAULT 1,
        joined_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        left_at DATETIME,
        last_active DATETIME DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (room_id) REFERENCES streaming_rooms (id),
        FOREIGN KEY (user_id) REFERENCES users (id),
        UNIQUE (user_id, room_id)
    );
    """
    
    # Create indexes
    indexes_sql = [
        "CREATE INDEX IF NOT EXISTS ix_streaming_rooms_match_id ON streaming_rooms (match_id);",
        "CREATE INDEX IF NOT EXISTS ix_streaming_rooms_is_active ON streaming_rooms (is_active);",
        "CREATE INDEX IF NOT EXISTS ix_streaming_sessions_room_id ON streaming_room_sessions (room_id);",
        "CREATE INDEX IF NOT EXISTS ix_streaming_sessions_user_id ON streaming_room_sessions (user_id);",
        "CREATE INDEX IF NOT EXISTS ix_streaming_sessions_is_active ON streaming_room_sessions (is_active);"
    ]
    
    try:
        with engine.connect() as conn:
            # Create tables
            conn.execute(text(streaming_rooms_sql))
            conn.execute(text(streaming_sessions_sql))
            
            # Create indexes
            for index_sql in indexes_sql:
                conn.execute(text(index_sql))
            
            conn.commit()
            print("Successfully created streaming room tables and indexes")
            
    except Exception as e:
        print(f"Error creating streaming tables: {e}")

if __name__ == "__main__":
    create_streaming_tables()