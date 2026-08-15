"""Simple DB connection smoke test.
Run (from repo root): python tests/test_db.py
Exits with code 0 if connection succeeded, 1 otherwise.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from db import connect_to_db

def main():
    conn = connect_to_db()
    if conn:
        print("[OK] Connected to MariaDB.")
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            print("[OK] Test query returned:", cur.fetchone())
        except Exception as e:
            print("[WARN] Connected but test query failed:", e)
        finally:
            conn.close()
        return 0
    else:
        print("[FAIL] Could not connect. Check credentials/network in db.py")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
