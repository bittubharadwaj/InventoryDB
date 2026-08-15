import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import mariadb
from db import connect_to_db

def run_query():
    conn = connect_to_db()
    if conn is None:
        print("Failed to connect to DB")
        return
    try:
        cur = conn.cursor()
        # Example queries to confirm data
        print("=== SHOW TABLES ===")
        cur.execute("SHOW TABLES")
        tables = cur.fetchall()
        for table in tables:
            print(table[0])

        print("\n=== COUNT IN PRODUCTS ===")
        cur.execute("SELECT COUNT(*) FROM PRODUCTS")
        count = cur.fetchone()
        print(f"Products: {count[0]}")

        print("\n=== SAMPLE FROM INGREDIENTS ===")
        cur.execute("SELECT * FROM INGREDIENTS LIMIT 3")
        rows = cur.fetchall()
        for row in rows:
            print(row)

        print("\n=== SAMPLE FROM PRODUCT_BATCHES ===")
        cur.execute("SELECT * FROM PRODUCT_BATCHES LIMIT 2")
        rows = cur.fetchall()
        for row in rows:
            print(row)

        conn.close()
    except mariadb.Error as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    run_query()