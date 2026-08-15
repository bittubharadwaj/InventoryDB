import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from db import connect_to_db

conn = connect_to_db()
if not conn:
    print('DB connect failed')
    exit(1)
cur = conn.cursor()
try:
    cur.execute('SELECT supplier_id, supplier_name FROM SUPPLIERS ORDER BY supplier_id')
    rows = cur.fetchall()
    if not rows:
        print('No suppliers found')
    else:
        for r in rows:
            print(r)
finally:
    conn.close()
