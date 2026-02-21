import sqlite3
import os

DATABASE_PATH = os.getenv('DATABASE_PATH', '/shared-data/trades.db')

def get_db():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        # Check existing columns
        cursor = conn.execute("PRAGMA table_info(trades)")
        columns = [row[1] for row in cursor.fetchall()]
        
        conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uti TEXT,
                bank_a_lei TEXT NOT NULL,
                bank_b_lei TEXT NOT NULL,
                asset_class TEXT NOT NULL,
                is_cleared BOOLEAN NOT NULL,
                platform TEXT NOT NULL,
                is_cross_border BOOLEAN NOT NULL,
                role TEXT NOT NULL,
                generator TEXT NOT NULL,
                message TEXT,
                status TEXT DEFAULT 'PENDING',
                initiated_by TEXT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                confirmed_at DATETIME
            )
        """)
        
        # Add status column if it doesn't exist
        if 'status' not in columns:
            conn.execute("ALTER TABLE trades ADD COLUMN status TEXT DEFAULT 'PENDING'")
        if 'initiated_by' not in columns:
            conn.execute("ALTER TABLE trades ADD COLUMN initiated_by TEXT")
        if 'confirmed_at' not in columns:
            conn.execute("ALTER TABLE trades ADD COLUMN confirmed_at DATETIME")
            
        conn.execute("CREATE INDEX IF NOT EXISTS idx_uti ON trades(uti)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON trades(timestamp)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_status ON trades(status)")
        conn.commit()
