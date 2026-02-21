"""
Database module for Bank Portal
Handles LEI validation and pending trades management
"""
import sqlite3
from pathlib import Path
from datetime import datetime

# Get LEI database path from environment or default
import os
LEI_DB_PATH = os.environ.get('LEI_DB_PATH', '/shared-data/lei_database.db')

# Local pending trades database
PENDING_DB_PATH = '/shared-data/pending_trades.db'


def get_lei_connection():
    """Get connection to LEI database"""
    return sqlite3.connect(str(LEI_DB_PATH))


def get_pending_connection():
    """Get connection to pending trades database"""
    return sqlite3.connect(str(PENDING_DB_PATH))


def init_pending_db():
    """Initialize the pending trades database"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    # Create pending_trades table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pending_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            trade_uuid TEXT UNIQUE NOT NULL,
            initiator_lei TEXT NOT NULL,
            counterparty_lei TEXT NOT NULL,
            asset_class TEXT NOT NULL,
            amount REAL DEFAULT 0,
            is_cleared INTEGER DEFAULT 0,
            platform TEXT NOT NULL,
            is_cross_border INTEGER DEFAULT 0,
            role TEXT NOT NULL,
            status TEXT DEFAULT 'PENDING',
            uti TEXT,
            rbi_response TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create indexes
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_initiator ON pending_trades(initiator_lei)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_counterparty ON pending_trades(counterparty_lei)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_status ON pending_trades(status)')
    
    conn.commit()
    conn.close()


def validate_lei(lei: str) -> bool:
    """
    Validate if a LEI exists in the LEI database and is ISSUED.
    
    Args:
        lei: The LEI to validate (20 character string)
    
    Returns:
        bool - True if LEI exists and is ISSUED
    """
    if not lei or len(lei) != 20:
        return False
    
    try:
        conn = get_lei_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT COUNT(*) FROM lei_records
            WHERE lei = ? AND entity_status = 'ISSUED'
        ''', (lei,))
        
        count = cursor.fetchone()[0]
        conn.close()
        
        return count > 0
    
    except Exception as e:
        print(f"Error validating LEI: {e}")
        return False


def get_entity_info(lei: str) -> dict:
    """Get entity information by LEI"""
    try:
        conn = get_lei_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT legal_name, entity_status, jurisdiction
            FROM lei_records
            WHERE lei = ?
        ''', (lei,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return {
                "lei": lei,
                "legal_name": row[0],
                "entity_status": row[1],
                "jurisdiction": row[2]
            }
    except Exception as e:
        print(f"Error getting entity info: {e}")
    
    return None


def create_pending_trade(trade_data: dict) -> dict:
    """
    Create a new pending trade request.
    
    Args:
        trade_data: Dictionary with trade details
    
    Returns:
        dict with trade details including trade_uuid
    """
    import uuid
    
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    trade_uuid = str(uuid.uuid4())
    
    cursor.execute('''
        INSERT INTO pending_trades (
            trade_uuid, initiator_lei, counterparty_lei, asset_class, amount,
            is_cleared, platform, is_cross_border, role, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING')
    ''', (
        trade_uuid,
        trade_data['initiator_lei'],
        trade_data['counterparty_lei'],
        trade_data['asset_class'],
        trade_data.get('amount', 0),
        1 if trade_data.get('is_cleared') else 0,
        trade_data['platform'],
        1 if trade_data.get('is_cross_border') else 0,
        trade_data['role']
    ))
    
    conn.commit()
    
    # Get the created trade
    cursor.execute('SELECT * FROM pending_trades WHERE trade_uuid = ?', (trade_uuid,))
    row = cursor.fetchone()
    conn.close()
    
    return dict_from_row(cursor, row)


def get_incoming_trades(lei: str) -> list:
    """Get all incoming pending trades for a LEI (where user is counterparty)"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM pending_trades 
        WHERE counterparty_lei = ? AND status = 'PENDING'
        ORDER BY created_at DESC
    ''', (lei,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict_from_row(cursor, row) for row in rows]


def get_outgoing_trades(lei: str) -> list:
    """Get all outgoing trades initiated by this LEI"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM pending_trades 
        WHERE initiator_lei = ?
        ORDER BY created_at DESC
    ''', (lei,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict_from_row(cursor, row) for row in rows]


def get_confirmed_trades(lei: str) -> list:
    """Get all confirmed trades for a LEI"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT * FROM pending_trades 
        WHERE (initiator_lei = ? OR counterparty_lei = ?) AND status = 'ACCEPTED'
        ORDER BY updated_at DESC
    ''', (lei, lei))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [dict_from_row(cursor, row) for row in rows]


def accept_trade(trade_uuid: str, counterparty_lei: str) -> dict:
    """Accept a trade and return the updated trade"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    # Verify the trade exists and user is the counterparty
    cursor.execute('''
        SELECT * FROM pending_trades 
        WHERE trade_uuid = ? AND counterparty_lei = ? AND status = 'PENDING'
    ''', (trade_uuid, counterparty_lei))
    
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None
    
    trade = dict_from_row(cursor, row)
    
    # Update status to ACCEPTED
    cursor.execute('''
        UPDATE pending_trades 
        SET status = 'ACCEPTED', updated_at = CURRENT_TIMESTAMP
        WHERE trade_uuid = ?
    ''', (trade_uuid,))
    
    conn.commit()
    
    # Get updated trade
    cursor.execute('SELECT * FROM pending_trades WHERE trade_uuid = ?', (trade_uuid,))
    row = cursor.fetchone()
    conn.close()
    
    return dict_from_row(cursor, row)


def reject_trade(trade_uuid: str, counterparty_lei: str) -> dict:
    """Reject a trade"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE pending_trades 
        SET status = 'REJECTED', updated_at = CURRENT_TIMESTAMP
        WHERE trade_uuid = ? AND counterparty_lei = ? AND status = 'PENDING'
    ''', (trade_uuid, counterparty_lei))
    
    conn.commit()
    
    # Get updated trade
    cursor.execute('SELECT * FROM pending_trades WHERE trade_uuid = ?', (trade_uuid,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict_from_row(cursor, row)
    return None


def update_trade_with_rbi_response(trade_uuid: str, uti: str, rbi_response: dict):
    """Update trade with RBI response after acceptance"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        UPDATE pending_trades 
        SET uti = ?, rbi_response = ?, updated_at = CURRENT_TIMESTAMP
        WHERE trade_uuid = ?
    ''', (uti, str(rbi_response), trade_uuid))
    
    conn.commit()
    conn.close()


def get_pending_count(lei: str) -> int:
    """Get count of pending incoming trades"""
    conn = get_pending_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT COUNT(*) FROM pending_trades 
        WHERE counterparty_lei = ? AND status = 'PENDING'
    ''', (lei,))
    
    count = cursor.fetchone()[0]
    conn.close()
    
    return count


def dict_from_row(cursor, row):
    """Convert a SQL row to dictionary using cursor description"""
    if row is None:
        return None
    columns = [desc[0] for desc in cursor.description]
    return dict(zip(columns, row))


# Initialize database on module import
init_pending_db()
