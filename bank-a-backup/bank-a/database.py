import sqlite3
import os
from config import settings

LEI_DB_PATH = os.path.join(settings.shared_data_dir, 'lei_database.db')

def validate_lei(lei: str) -> bool:
    try:
        conn = sqlite3.connect(LEI_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT entity_status FROM lei_records WHERE lei = ?", (lei,))
        row = cursor.fetchone()
        conn.close()
        return row is not None and row[0] == 'ISSUED'
    except sqlite3.Error:
        return False
