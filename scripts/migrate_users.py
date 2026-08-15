import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import bcrypt
from db import connect_to_db

USER_JSON = Path(__file__).resolve().parent.parent / "db" / "users.json"


def hash_password(plain: str) -> bytes:
    return bcrypt.hashpw(plain.encode('utf-8'), bcrypt.gensalt())


def migrate_from_users_table():
    """Migrate users from USERS table to APP_USERS table"""
    conn = connect_to_db()
    if conn is None:
        print("Failed to connect to DB; aborting migration")
        return

    cur = conn.cursor()

    # Get all users from USERS table with their entity IDs
    cur.execute("""
        SELECT u.user_id, u.username, u.password, u.role_code,
               s.supplier_id, m.manufacturer_id
        FROM USERS u
        LEFT JOIN SUPPLIERS s ON u.user_id = s.user_id
        LEFT JOIN MANUFACTURERS m ON u.user_id = m.user_id
        ORDER BY u.user_id
    """)

    users = cur.fetchall()

    for user_row in users:
        user_id, username, password_plain, role_code, supplier_id, manufacturer_id = user_row

        # Hash the password
        pw_hash = hash_password(password_plain)

        # Map role_code to role (Manufacturer/Supplier/Viewer)
        role = role_code  # They should already be in the right format

        # Insert into APP_USERS
        try:
            cur.execute(
                "INSERT INTO APP_USERS (username, password_hash, role, manufacturer_id, supplier_id) VALUES (?, ?, ?, ?, ?)",
                (username, pw_hash.decode('utf-8'), role, manufacturer_id, supplier_id)
            )
            print(f"Inserted user: {username} (role: {role})")
        except Exception as e:
            print(f"Skipping {username}: {e}")

    conn.commit()
    conn.close()
    print("Migration from USERS table complete.")


def migrate():
    with open(USER_JSON, 'r') as f:
        users = json.load(f)

    conn = connect_to_db()
    if conn is None:
        print("Failed to connect to DB; aborting migration")
        return

    cur = conn.cursor()

    for username, info in users.items():
        pw = info.get('password')
        role = info.get('role')
        entity = info.get('entity_id')

        pw_hash = hash_password(pw)

        manufacturer_id = None
        supplier_id = None
        if role == 'Manufacturer':
            manufacturer_id = entity
        elif role == 'Supplier':
            supplier_id = entity

        try:
            cur.execute(
                "INSERT INTO APP_USERS (username, password_hash, role, manufacturer_id, supplier_id) VALUES (?, ?, ?, ?, ?)",
                (username, pw_hash.decode('utf-8'), role, manufacturer_id, supplier_id)
            )
            print(f"Inserted user: {username}")
        except Exception as e:
            print(f"Skipping {username}: {e}")

    conn.commit()
    conn.close()
    print("Migration complete.")


if __name__ == '__main__':
    print("Choose migration type:")
    print("1. Migrate from users.json file")
    print("2. Migrate from USERS table (populated by insert.sql)")
    choice = input("Enter choice (1 or 2): ").strip()

    if choice == "2":
        migrate_from_users_table()
    else:
        migrate()
