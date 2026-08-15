#!/usr/bin/env python3
"""
Smoke test for app user authentication and role-based access.
Tests login, signup, and basic DB queries.
Run after migration: python smoke_test.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

# NOTE: importing main triggers Tkinter GUI construction at module scope
# (main.py builds its login window outside any __main__ guard), so this
# will pop a real window and requires a display. Not a clean headless test.
from main import get_user_from_db, create_user_in_db
from db import connect_to_db, _run_query

def test_db_connection():
    print("Testing DB connection...")
    conn = connect_to_db()
    if conn:
        conn.close()
        print("✓ DB connection OK")
        return True
    else:
        print("✗ DB connection failed")
        return False

def test_user_creation():
    print("Testing user creation...")
    # Create a test user
    res = create_user_in_db("testuser", "testpass", "Manufacturer", 1)
    if res == "User created":
        print("✓ User creation OK")
        return True
    else:
        print(f"✗ User creation failed: {res}")
        return False

def test_user_login():
    print("Testing user login...")
    user = get_user_from_db("testuser")
    if user and user['username'] == 'testuser':
        print("✓ User retrieval OK")
        return True
    else:
        print("✗ User retrieval failed")
        return False

def test_db_queries():
    print("Testing basic DB queries...")
    try:
        rows, cols = _run_query("SELECT COUNT(*) FROM PRODUCTS", columns=["count"])
        if rows and rows[0][0] > 0:
            print(f"✓ PRODUCTS query OK (count: {rows[0][0]})")
        else:
            print("✗ PRODUCTS query failed")
            return False
        rows, cols = _run_query("SELECT COUNT(*) FROM SUPPLIERS", columns=["count"])
        if rows and rows[0][0] > 0:
            print(f"✓ SUPPLIERS query OK (count: {rows[0][0]})")
        else:
            print("✗ SUPPLIERS query failed")
            return False
        return True
    except Exception as e:
        print(f"✗ DB query error: {e}")
        return False

if __name__ == '__main__':
    print("Running smoke tests...\n")
    all_passed = True
    all_passed &= test_db_connection()
    all_passed &= test_user_creation()
    all_passed &= test_user_login()
    all_passed &= test_db_queries()
    print("\n" + ("All tests passed! ✓" if all_passed else "Some tests failed ✗"))