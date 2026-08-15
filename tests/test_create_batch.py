import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import db as q

# Generate Bxxxx batch id
batch_id = f"B{int(time.time() * 1000) % 10000:04d}"
quantity = 100.0
cost = 0.5
received = "2025-11-16"
exp = "2026-03-16"

conn = q.connect_to_db()
if not conn:
    print('Failed to connect to DB; aborting test')
    raise SystemExit(1)

cur = conn.cursor()
# pick an existing ingredient and supplier
cur.execute("SELECT ingredient_id FROM INGREDIENTS LIMIT 1")
row = cur.fetchone()
if not row:
    print('No ingredients found in DB to test with')
    conn.close()
    raise SystemExit(1)
ingredient_id = row[0]

cur.execute("SELECT supplier_id FROM SUPPLIERS LIMIT 1")
row = cur.fetchone()
if not row:
    print('No suppliers found in DB to test with')
    conn.close()
    raise SystemExit(1)
supplier_id = row[0]

lot_number = f"{ingredient_id}-{supplier_id}-{batch_id}"

print('Attempting to create ingredient batch (legacy path) with lot_number =', lot_number)
res = q.create_ingredient_batch(lot_number, ingredient_id, supplier_id, quantity, cost, received, exp)
print('create_product_batch result:', res)

if isinstance(res, str) and res.startswith('Error:'):
    print('Falling back to record_ingredient_receipt path')
    # record_ingredient_receipt will build lot_number internally
    # formulation_id: try None
    res2 = q.record_ingredient_receipt(ingredient_id, supplier_id, batch_id, quantity, cost, None, received, exp)
    print('record_ingredient_receipt result:', res2)
    # verify using constructed lot_number
    lot_number = f"{ingredient_id}-{supplier_id}-{batch_id}"

# Verify inserted row (search recent rows for this ingredient & supplier)
try:
    cur = conn.cursor()
    cur.execute("SELECT ingredient_batch_id, lot_number, ingredient_id, supplier_id, quantity_on_hand_oz, received_date FROM INGREDIENT_BATCHES WHERE ingredient_id = ? AND supplier_id = ? ORDER BY received_date DESC LIMIT 5", (ingredient_id, supplier_id))
    rows = cur.fetchall()
    print('Recent rows for ingredient/supplier:', rows)
finally:
    conn.close()
