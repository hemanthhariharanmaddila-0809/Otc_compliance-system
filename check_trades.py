import sqlite3
conn = sqlite3.connect('shared-data/trades.db')
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
print("Tables:", cursor.fetchall())
cursor.execute("SELECT * FROM trades")
rows = cursor.fetchall()
print(f"Total trades: {len(rows)}")
for row in rows:
    print(row)
conn.close()
