"""Utility to execute SQL files against the configured MariaDB database.

Usage (run from the repo root):
  python scripts/load_sql.py db/tables.sql db/create_users_table.sql db/triggers.sql

Notes:
- Statements are split on semicolons or custom delimiters. Lines starting with -- are ignored.
- Handles DELIMITER changes for functions/procedures.
- Ensures each CREATE TRIGGER ends with a semicolon after END in your .sql files.
- Large files: this splitter handles DELIMITER and triggers.
"""
import sys
from pathlib import Path
from typing import List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import mariadb
from db import connect_to_db
import re

IGNORED_PREFIXES = ("--",)  # could add '#'

TRIGGER_START_RE = re.compile(r"CREATE( OR REPLACE)? TRIGGER", re.IGNORECASE)

def read_sql_file(path: Path) -> List[str]:
    """Parse an .sql file into executable statements.
    Handles TRIGGER blocks (BEGIN ... END;) as a single statement despite inner semicolons.
    Also handles DELIMITER changes for functions/procedures.
    NOTE: Assumes DELIMITER is set before multi-statement blocks.
    """
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    statements: List[str] = []
    normal_buffer: List[str] = []
    in_trigger = False
    trigger_buffer: List[str] = []
    delimiter = ";"  # Default delimiter

    def clean_line(line: str) -> str:
        """Remove -- comments from line."""
        idx = line.find('--')
        if idx != -1:
            line = line[:idx]
        return line.strip()

    def flush_normal():
        nonlocal normal_buffer
        stmt = "\n".join(normal_buffer).strip().rstrip(delimiter).strip()
        if stmt:
            statements.append(stmt)
        normal_buffer = []

    for raw_line in lines:
        line = raw_line.rstrip()
        stripped = line.strip()
        # Skip comment lines and blank lines
        if not stripped or stripped.startswith(IGNORED_PREFIXES):
            continue
        clean_stripped = clean_line(line)
        if stripped.upper().startswith("DELIMITER "):
            # Change delimiter
            delimiter = stripped.split()[1]
            continue
        if in_trigger:
            trigger_buffer.append(line)
            upper_stripped = clean_stripped.upper()
            if upper_stripped.endswith(delimiter.upper()):
                # Only a bare "END<delimiter>" closes the trigger body.
                # "END IF<delim>", "END WHILE<delim>", "END LOOP<delim>", etc.
                # close inner compound statements, not the trigger itself.
                body = upper_stripped[: -len(delimiter)].strip()
                if body == 'END':
                    stmt = "\n".join(trigger_buffer).strip().rstrip(delimiter).strip()
                    statements.append(stmt)
                    trigger_buffer = []
                    in_trigger = False
            continue
        # Not currently in trigger block
        if TRIGGER_START_RE.search(clean_stripped):
            # Flush any accumulated normal statement before starting trigger
            if normal_buffer:
                # Only flush if buffer ends with delimiter or is standalone
                if clean_line(normal_buffer[-1]).endswith(delimiter):
                    flush_normal()
            in_trigger = True
            trigger_buffer.append(line)
            continue
        # Accumulate normal statements
        normal_buffer.append(line)
        if clean_stripped.endswith(delimiter):
            flush_normal()

    # Flush any trailing buffers
    if in_trigger and trigger_buffer:
        # Attempt best-effort finalize
        stmt = "\n".join(trigger_buffer).strip().rstrip(delimiter).strip()
        if not stmt.endswith(delimiter):
            stmt = stmt + delimiter
        statements.append(stmt)
    elif normal_buffer:
        flush_normal()

    # Remove empty statements
    statements = [s for s in statements if s and not s.isspace()]
    return statements

def execute_statements(statements: List[str]):
    conn = connect_to_db()
    if conn is None:
        print("[FAIL] Cannot connect to DB; aborting execution.")
        return False
    try:
        cur = conn.cursor()
        for i, stmt in enumerate(statements, start=1):
            s = stmt.strip()
            if not s:
                continue
            print(f"[EXEC {i}] {s.splitlines()[0][:80]}...")
            try:
                cur.execute(s)
            except mariadb.Error as e:
                print(f"[ERROR] Statement {i} failed: {e}\n-- Full statement --\n{s}\n")
                conn.rollback()
                return False
        conn.commit()
        print("[OK] All statements executed successfully.")
        return True
    finally:
        conn.close()

def main(args: List[str]):
    if not args:
        print("Provide at least one .sql file path.")
        return 1
    all_statements: List[str] = []
    for arg in args:
        path = Path(arg)
        if not path.exists():
            print(f"[WARN] File not found: {path}")
            continue
        stmts = read_sql_file(path)
        print(f"Loaded {len(stmts)} statements from {path.name}")
        all_statements.extend(stmts)
    if not all_statements:
        print("No statements to execute.")
        return 1
    ok = execute_statements(all_statements)
    return 0 if ok else 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
