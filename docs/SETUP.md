# Setup Guide

## Prerequisites

- **Python 3.8+**
- A MariaDB-compatible server, reachable over the network. Any of the following work:
  - A free-tier managed instance (e.g. [Layerbase](https://layerbase.com), Aiven)
  - A local install (`brew install mariadb` on macOS)
  - A school/organization-provided MariaDB server
- The native MariaDB client library, required by the `mariadb` Python package:
  - macOS: `brew install mariadb-connector-c`
  - Debian/Ubuntu: `sudo apt-get install libmariadb-dev`

## 1. Install Python dependencies

```bash
pip install -r requirements.txt
```

## 2. Configure your database connection

```bash
cp .env.example .env
```

Edit `.env` with your real values:

```
DB_HOST=your-host
DB_PORT=your-port
DB_USER=your-username
DB_PASSWORD=your-password
DB_NAME=your-database-name
DB_SSL=true   # set to false only for a local install without TLS configured
```

`.env` is gitignored — never commit it.

## 3. Load the schema

```bash
python scripts/load_sql.py db/tables.sql db/create_users_table.sql db/triggers.sql
```

This creates all tables, views, stored procedures, functions, and triggers, plus the
`APP_USERS` authentication table.

> **Note:** `db/insert.sql` (sample seed data) currently fails to load — see
> [Known Issues](#known-issues) below. Schema and triggers load cleanly on their own.

## 4. Migrate users into the database

```bash
python scripts/migrate_users.py
```

Choose option `1` to migrate from `db/users.json` (bcrypt-hashes each password before
storing it in `APP_USERS`).

Default accounts after migration (passwords are placeholders — change them):

| Username | Password | Role | Entity ID |
|---|---|---|---|
| `admin` | `admin123` | Admin | — |
| `test` | `test123` | Manufacturer | 1 |
| `bharadwaj_m` | `changeme123` | Manufacturer | 2 |
| `bharadwaj_v` | `changeme123` | Viewer | — |
| `bharadwaj_s` | `changeme123` | Supplier | 20 |

## 5. Run the app

```bash
python src/main.py
```

Log in with any of the accounts above. What you see after login depends on role:
Admin sees every menu, Manufacturer/Supplier/Viewer each see only their own.

## Diagnostics

```bash
python tests/test_db.py        # connectivity-only smoke test
python scripts/check_db.py     # dumps table contents (SHOW TABLES, sample rows)
python scripts/list_suppliers.py
```

## Known Issues

These are open, verified bugs — not yet fixed:

- **`db/insert.sql` won't load as-is**: it inserts into an `owner_manufacturer_id`
  column on `INGREDIENT_BATCHES` that doesn't exist in `db/tables.sql`.
- **"Almost Expired" report always errors**: a date filter is computed but never
  passed as a query parameter.
- **Default "Create Product Batch" (FEFO) path fails**: the insert is missing two
  `NOT NULL` columns (`plan_id`, `cost_per_unit`).
- **Manual lot-selection batch creation silently records nothing**: a JSON key
  mismatch between the GUI and the stored procedure means zero inventory gets
  consumed and cost computes to $0, with no error raised.
- **"Set Active Plan" crashes** on any product with a non-numeric name.
- **Supplier auto-prefill assumes contiguous 1-based supplier IDs** — breaks with
  the seeded IDs (20/21).

See `tests/smoke_test.py`'s and `tests/test_create_batch.py`'s inline comments for
additional caveats on those two scripts specifically.
