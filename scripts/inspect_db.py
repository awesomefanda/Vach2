import sqlite3
import sys
from pathlib import Path

# Ensure project root is on sys.path so `config` and `src` imports work
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config.settings as s

DB_PATH = s.DATABASE_PATH

print(f"Using database: {DB_PATH}\n")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

# List tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;")
tables = [r[0] for r in cur.fetchall()]
print("Tables:", tables)

for t in tables:
    print(f"\n--- TABLE: {t} ---")
    # Show schema
    try:
        cur.execute(f"PRAGMA table_info('{t}')")
        cols = cur.fetchall()
        col_names = [c[1] for c in cols]
        print("Columns:", col_names)
    except Exception as e:
        print("Could not get schema:", e)

    # Show first 20 rows
    try:
        cur.execute(f"SELECT * FROM \"{t}\" LIMIT 20")
        rows = cur.fetchall()
        if not rows:
            print("(no rows)")
        else:
            # Print header
            print('|'.join(col_names))
            for r in rows:
                print('|'.join([str(x) if x is not None else 'NULL' for x in r]))
    except Exception as e:
        print("Could not query table:", e)

conn.close()
print('\nDone')
