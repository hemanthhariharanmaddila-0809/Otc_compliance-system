import sqlite3
import random
import string
from datetime import datetime, timedelta

DB_PATH = "lei_database.db"
NUM_LEIS = 10000

JURISDICTIONS = ["IN", "US", "GB", "JP", "SG", "DE", "CA", "FR", "AU", "CH"]
JURISDICTION_WEIGHTS = [30, 20, 10, 8, 8, 6, 5, 5, 4, 4]

def random_lei():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=20))

def random_date(start, end):
    return start + timedelta(days=random.randint(0, (end - start).days))

def main():
    print(f"Generating {NUM_LEIS} LEI records...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Create table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lei_records (
            lei TEXT PRIMARY KEY,
            legal_name TEXT NOT NULL,
            entity_status TEXT NOT NULL,
            jurisdiction TEXT NOT NULL,
            registration_date TEXT NOT NULL,
            next_renewal TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_legal_name ON lei_records(legal_name)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_entity_status ON lei_records(entity_status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jurisdiction ON lei_records(jurisdiction)")

    # Clear old data
    cursor.execute("DELETE FROM lei_records")

    today = datetime.now()
    start_date = today - timedelta(days=5*365)

    records = []
    # Generate sample LEIs first (these will be guaranteed to exist)
    sample_leis = [
        ("529900VJF1UT24P4TX07", "HDFC Bank", "ISSUED", "IN", 
         today.isoformat(), (today + timedelta(days=365)).isoformat()),
        ("549300RXQPK7W7ODW244", "SBI", "ISSUED", "IN",
         today.isoformat(), (today + timedelta(days=365)).isoformat()),
        ("IN123456789012345678", "ICICI Bank", "ISSUED", "IN",
         today.isoformat(), (today + timedelta(days=365)).isoformat()),
        ("US987654321098765432", "Axis Bank", "ISSUED", "IN",
         today.isoformat(), (today + timedelta(days=365)).isoformat()),
    ]
    records.extend(sample_leis)

    # Generate random LEIs
    for i in range(NUM_LEIS - len(sample_leis)):
        lei = random_lei()
        legal_name = f"Entity_{lei[:8]}"
        status = "ISSUED" if random.random() < 0.8 else "LAPSED"
        jurisdiction = random.choices(JURISDICTIONS, weights=JURISDICTION_WEIGHTS)[0]
        reg_date = random_date(start_date, today)
        next_renewal = reg_date + timedelta(days=365)
        records.append((lei, legal_name, status, jurisdiction,
                        reg_date.isoformat(), next_renewal.isoformat()))

        if i % 1000 == 0:
            print(f"Generated {i + len(sample_leis)} records...")

    # Insert all records
    cursor.executemany("""
        INSERT INTO lei_records (lei, legal_name, entity_status, jurisdiction, registration_date, next_renewal)
        VALUES (?, ?, ?, ?, ?, ?)
    """, records)

    conn.commit()
    
    # Verify sample LEIs exist
    cursor.execute("SELECT lei, entity_status FROM lei_records WHERE lei IN (?, ?, ?, ?)",
                   ("529900VJF1UT24P4TX07", "549300RXQPK7W7ODW244", 
                    "IN123456789012345678", "US987654321098765432"))
    sample_results = cursor.fetchall()
    print(f"\nSample LEIs in database: {len(sample_results)}/4")
    for row in sample_results:
        print(f"  - {row[0]}: {row[1]}")
    
    conn.close()
    print(f"\n✅ Inserted {len(records)} LEI records into {DB_PATH}")

if __name__ == "__main__":
    main()
