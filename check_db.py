import sqlite3
conn = sqlite3.connect('shared-data/lei_database.db')
count = conn.execute('SELECT COUNT(*) FROM lei_records').fetchone()[0]
print(f"Total records: {count}")
sample = conn.execute('SELECT LEI FROM lei_records LIMIT 5').fetchall()
print("Sample LEIs:")
for s in sample:
    print(s[0])
conn.close()
