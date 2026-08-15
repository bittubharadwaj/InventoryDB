# InventoryDB

Tracks ingredient batches through manufacturing into finished products — enforcing FEFO expiration rules and ingredient-safety checks, with full recall traceability — via a role-based Tkinter desktop app backed by a 15-table MariaDB schema.

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/github/license/bittubharadwaj/InventoryDB)

## Problem / Motivation

Food and ingredient manufacturers need to know exactly which supplier lot went into which product batch, in case of a recall. They need to consume ingredient stock in expiration order (FEFO — First-Expired-First-Out) to avoid waste, and prevent incompatible ingredients from ever ending up in the same product. These are real regulatory and food-safety concerns, not just application features — so this project pushes several of those rules down into the database itself (triggers, stored procedures) rather than relying on the GUI alone to enforce them.

## Architecture

```mermaid
flowchart LR
    U[Desktop User] -->|Tkinter GUI| A[src/main.py]
    A -->|role-based menu| R{Admin / Manufacturer / Supplier / Viewer}
    A -->|calls| D[src/db.py data layer]
    D -->|MariaDB Connector, TLS| S[(MariaDB Server)]
    S --> SCH[Schema: Products, Ingredients,\nBatches, Recipes, Suppliers]
    S --> AUTH[(APP_USERS: bcrypt-hashed)]
```

## Tech Stack

| Layer | Tools / Technologies |
|---|---|
| GUI | Python, Tkinter |
| Application logic | Python (`src/main.py`, `src/db.py`) |
| Database | MariaDB — stored procedures, triggers, views, functions |
| DB connectivity | MariaDB Connector/Python, TLS |
| Auth | bcrypt password hashing |
| Config | python-dotenv (`.env`) |
| CI | GitHub Actions (dependency install + syntax check) |

## Project Structure

```
InventoryDB/
├── src/            # application code (main.py GUI, db.py data-access layer)
├── db/             # schema, triggers, seed data, legacy user export
├── scripts/        # one-time/admin utilities (schema loader, user migration, diagnostics)
├── tests/          # connectivity + functional smoke tests
├── docs/           # full setup guide and known issues
└── .github/workflows/ci.yml
```

## Setup and Run

Full walkthrough (including sample credentials and known issues): [docs/SETUP.md](docs/SETUP.md)

```bash
# 1. Clone
git clone https://github.com/bittubharadwaj/InventoryDB.git
cd InventoryDB

# 2. Install dependencies (macOS also needs: brew install mariadb-connector-c)
pip install -r requirements.txt

# 3. Configure your database connection
cp .env.example .env
# fill in .env with your MariaDB host/port/user/password/database

# 4. Load the schema
python scripts/load_sql.py db/tables.sql db/create_users_table.sql db/triggers.sql

# 5. Migrate starter accounts into the database
python scripts/migrate_users.py   # choose option 1

# 6. Run
python src/main.py
```

## Results / Impact

- Schema of **15 tables**, **26 stored procedures**, **6 triggers**, **3 views**, and **3 functions**, enforcing FEFO lot allocation, do-not-combine ingredient safety checks, and ingredient-to-product traceability at the database layer, not just in application code.
- Role-based access spanning **4 permission levels** (Admin / Manufacturer / Supplier / Viewer), each restricted to its own menu at the GUI layer.
- Authentication migrated from a plaintext JSON user store to bcrypt-hashed credentials in a dedicated `APP_USERS` table.

## Key Challenges and What I Learned

- Diagnosed a database connection that hung indefinitely instead of failing outright — tracing it to a missing `connect_timeout` revealed the real issue was network reachability, not bad credentials.
- Found and fixed a parsing bug in a custom SQL-file loader (`scripts/load_sql.py`): its trigger-block parser matched the first line starting with `END` and ending in the statement delimiter, so a trigger body containing `END IF;` before its real closing `END;` got silently truncated.
- Removed hardcoded database credentials and a reused plaintext password from the codebase in favor of environment-variable configuration and bcrypt hashing, before the repository went public.
- Cross-referenced ~54 GUI-to-data-layer function calls against the actual SQL schema to separate genuinely broken code paths (e.g. a batch-creation `INSERT` missing `NOT NULL` columns) from unused dead code left over from earlier iterations.

## Future Improvements

- [ ] Fix `db/insert.sql`'s `owner_manufacturer_id` column mismatch so seed data loads cleanly
- [ ] Fix the default FEFO batch-creation `INSERT` (missing `plan_id`, `cost_per_unit`)
- [ ] Fix the manual lot-selection JSON key mismatch that silently records zero ingredient consumption
- [ ] Replace `tests/smoke_test.py` (which pops a real GUI window as a side effect) with a headless test suite
- [ ] Fix the "Set Active Plan" crash on products with non-numeric names
