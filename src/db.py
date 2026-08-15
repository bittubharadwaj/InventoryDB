import os
import mariadb
import sys
import json
from tkinter import messagebox

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def connect_to_db():
    """
    Connects to MariaDB using credentials from environment variables
    (see .env.example for the required keys) and returns the connection object.
    """
    host = os.environ.get("DB_HOST", "127.0.0.1")
    port = int(os.environ.get("DB_PORT", "3306"))
    user = os.environ.get("DB_USER", "root")
    password = os.environ.get("DB_PASSWORD", "")
    database = os.environ.get("DB_NAME", "")
    use_ssl = os.environ.get("DB_SSL", "true").strip().lower() == "true"

    try:
        conn = mariadb.connect(
            user=user,
            password=password,
            host=host,
            port=port,
            database=database,
            ssl=use_ssl,
            connect_timeout=10
        )
        print("Successfully connected to DB!")
        return conn  # <--- return the connection object
    except mariadb.Error as e:
        messagebox.showerror("DB Error", f"Error connecting to MariaDB: {e}")
        return None  # return None if connection fails

"""Query helpers returning (rows, columns) tuples.
These versions use direct SELECT statements instead of stored procedures
so the GUI works without needing procedures installed.
"""

def _run_query(sql, params=(), columns=None, empty_row=None):
    conn = connect_to_db()
    if conn is None:
        return ([["Failed to connect to DB"]], ["Error"])
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()
        conn.close()
        if not rows:
            if empty_row is None:
                empty_row = ["No data"] + ["" for _ in range(len(columns) - 1 if columns else 0)]
            return ([empty_row], columns if columns else [])
        return (rows, columns)
    except mariadb.Error as e:
        return ([[f"Query Error: {e}"]], ["Error"])

def last_batch_ingredients():
    columns = ["Ingredient Name", "Lot Number"]
    sql = """
    SELECT i.ingredient_name, ib.lot_number FROM PRODUCT_BATCHES pb
    JOIN BATCH_CONSUMPTION bc ON pb.lot_number = bc.product_batch_id
    JOIN INGREDIENT_BATCHES ib ON bc.ingredient_batch_id = ib.lot_number
    JOIN INGREDIENTS i ON ib.ingredient_id = i.ingredient_id
    WHERE pb.product_id = 100 AND pb.manufacturer_id = 
        (SELECT manufacturer_id FROM MANUFACTURERS WHERE user_id = 'MFG001')
      AND pb.production_date = (
            SELECT MAX(production_date) FROM PRODUCT_BATCHES WHERE product_id = 100
              AND manufacturer_id = 
                 (SELECT manufacturer_id FROM MANUFACTURERS WHERE user_id = 'MFG001'));
    """
    return _run_query(sql, columns=columns, empty_row=["No data found", ""])

def supplier_spend_by_manufacturer():
    columns = ["Supplier", "Total Spent"]
    sql = """
    SELECT s.supplier_name AS Supplier,
        SUM(ib.unit_cost_per_oz * ib.quantity_received_oz) AS Total_Spent
    FROM INGREDIENT_BATCHES ib
    JOIN SUPPLIERS s ON ib.supplier_id = s.supplier_id
    GROUP BY s.supplier_name
    ORDER BY Total_Spent DESC;
    """
    return _run_query(sql, columns=columns, empty_row=["No data", ""])

def product_unit_cost():
    columns = ["Product ID", "Product Name", "Lot Number", "Unit Cost"]
    sql = """
    SELECT pb.product_id, p.product_name, pb.lot_number,
           ROUND(SUM(bc.extended_cost_snapshot) / pb.quantity_produced_units, 4) AS unit_cost
    FROM PRODUCT_BATCHES pb
    JOIN BATCH_CONSUMPTION bc ON pb.lot_number = bc.product_batch_id
    JOIN PRODUCTS p ON pb.product_id = p.product_id
    WHERE pb.lot_number = '100-MFG001-B0901'
    GROUP BY pb.product_id, p.product_name, pb.lot_number, pb.quantity_produced_units;
    """
    return _run_query(sql, columns=columns, empty_row=["No data", "", "", ""])


# ------------------------------
# Stored-procedure wrappers
# ------------------------------
def sp_supplier_define_ingredient(p_supplier_id, p_ingredient_name, p_ingredient_type,
                                  p_version_no, p_pack_size_oz, p_price_per_pack,
                                  p_effective_start=None, p_effective_end=None,
                                  p_is_active=1, p_json_children=None):
    """Call sp_supplier_define_ingredient stored procedure. Returns (ingredient_id, formulation_id) on success or error string."""
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_supplier_define_ingredient', (
            p_supplier_id, p_ingredient_name, p_ingredient_type,
            p_version_no, p_pack_size_oz, p_price_per_pack,
            p_effective_start, p_effective_end, p_is_active, p_json_children
        ))
        # procedure selects ingredient_id, formulation_id
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_supplier_intake_ingredient_batch(p_ingredient_id, p_supplier_id, 
                                        p_ingredient_batch_id, p_quantity_received_oz, p_unit_cost_per_oz,
                                        p_received_date, p_expiration_date, p_formulation_id):
    """Call sp_supplier_intake_ingredient_batch to insert an ingredient batch and return lot number."""
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_supplier_intake_ingredient_batch', (
            p_ingredient_id, p_supplier_id,
            p_ingredient_batch_id, p_quantity_received_oz, p_unit_cost_per_oz,
            p_received_date, p_expiration_date, p_formulation_id
        ))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_product_create(p_manufacturer_id, p_category_id, p_product_number, p_product_name, p_standard_batch_units):
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_product_create', (
            p_manufacturer_id, p_category_id, p_product_number, p_product_name, p_standard_batch_units
        ))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_recipe_plan_create(p_manufacturer_id, p_product_id, p_version_number, p_created_date=None, p_is_active=1):
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_recipe_plan_create', (
            p_manufacturer_id, p_product_id, p_version_number, p_created_date, p_is_active
        ))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_recipe_plan_add_item(p_plan_id, p_ingredient_id, p_qty_required_oz):
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_recipe_plan_add_item', (p_plan_id, p_ingredient_id, p_qty_required_oz))
        conn.commit()
        conn.close()
        return "OK"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_create_product_batch(p_product_id, p_manufacturer_id, p_plan_id, p_produced_units, p_batch_id, p_production_date, p_expiration_date, p_json_consumptions, p_auto_select_fefo):
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_create_product_batch', (
            p_product_id, p_manufacturer_id, p_plan_id, p_produced_units, p_batch_id, p_production_date, p_expiration_date, p_json_consumptions, p_auto_select_fefo
        ))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"
def conflicting_ingredients():
    columns = ["Ingredient in Product", "Conflicting Ingredient"]
    sql = """
    SELECT DISTINCT i1.ingredient_name AS ingredient_in_product, i2.ingredient_name AS conflicting_ingredient
    FROM PRODUCT_BATCHES pb
    JOIN BATCH_CONSUMPTION bc ON pb.lot_number = bc.product_batch_id
    JOIN INGREDIENT_BATCHES ib1 ON bc.ingredient_batch_id = ib1.lot_number
    JOIN INGREDIENTS i1 ON ib1.ingredient_id = i1.ingredient_id
    JOIN DO_NOT_COMBINE dnc ON ib1.ingredient_id = dnc.ingredient_id_a OR ib1.ingredient_id = dnc.ingredient_id_b
    JOIN INGREDIENTS i2 ON i2.ingredient_id = CASE WHEN ib1.ingredient_id = dnc.ingredient_id_a THEN dnc.ingredient_id_b ELSE dnc.ingredient_id_a END
    WHERE pb.lot_number = '100-MFG001-B0901';
    """
    return _run_query(sql, columns=columns, empty_row=["No conflicts found", ""])

def manufacturers_not_supplied_by_supplier():
    columns = ["Manufacturer ID", "Manufacturer Name"]
    sql = """
    SELECT m.manufacturer_id, m.manufacturer_name FROM MANUFACTURERS m
    WHERE m.manufacturer_id NOT IN (
        SELECT COUNT(*) FROM INGREDIENT_BATCHES ib WHERE ib.supplier_id = 21);
    """
    return _run_query(sql, columns=columns, empty_row=["None found", ""])

def select_test_table():
    columns = ["Product ID", "Product Name", "Category"]
    sql = """
    SELECT product_id, product_name, category_id FROM PRODUCTS;
    """
    return _run_query(sql, columns=columns, empty_row=["No products", "", ""])

def product_ingredient_list():
    columns = ["Product Name", "Ingredient Name", "Quantity Required (oz)"]
    sql = """
    SELECT p.product_name, i.ingredient_name, ri.quantity_required_oz
    FROM PRODUCTS p
    JOIN RECIPE_PLANS rp ON p.product_id = rp.product_id
    JOIN RECIPE_INGREDIENTS ri ON rp.plan_id = ri.plan_id
    JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
    ORDER BY p.product_name, i.ingredient_name;
    """
    return _run_query(sql, columns=columns, empty_row=["No data", "", ""])

def products_list():
    columns = ["Product ID", "Product Number", "Product Name", "Category", "Manufacturer"]
    sql = """
    SELECT p.product_id, p.product_number, p.product_name, c.category_name, m.manufacturer_name
    FROM PRODUCTS p
    JOIN CATEGORIES c ON p.category_id = c.category_id
    JOIN MANUFACTURERS m ON p.manufacturer_id = m.manufacturer_id
    ORDER BY p.product_id;
    """
    return _run_query(sql, columns=columns, empty_row=["No products", "", "", "", ""])

def product_bom_list():
    columns = ["Plan ID", "Product Name", "Ingredient Name", "Quantity Required (oz)"]
    sql = """
    SELECT rp.plan_id, p.product_name, i.ingredient_name, ri.quantity_required_oz
    FROM RECIPE_PLANS rp
    JOIN PRODUCTS p ON rp.product_id = p.product_id
    JOIN RECIPE_INGREDIENTS ri ON rp.plan_id = ri.plan_id
    JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
    ORDER BY rp.plan_id, i.ingredient_name;
    """
    return _run_query(sql, columns=columns, empty_row=["No BOM data", "", "", ""])

def ingredient_batches_list():
    columns = ["Batch ID", "Ingredient Name", "Supplier", "Lot Number", "On Hand (oz)", "Expiration Date"]
    sql = """
    SELECT ib.ingredient_batch_id, i.ingredient_name, s.supplier_name, ib.lot_number, ib.quantity_on_hand_oz, ib.expiration_date
    FROM INGREDIENT_BATCHES ib
    JOIN INGREDIENTS i ON ib.ingredient_id = i.ingredient_id
    JOIN SUPPLIERS s ON ib.supplier_id = s.supplier_id
    ORDER BY ib.ingredient_batch_id;
    """
    return _run_query(sql, columns=columns, empty_row=["No batches", "", "", "", "", ""])

def product_batches_list():
    columns = ["Batch ID", "Product Name", "Lot Number", "Quantity Produced", "Production Date"]
    sql = """
    SELECT pb.product_batch_id, p.product_name, pb.lot_number, pb.quantity_produced_units, pb.production_date
    FROM PRODUCT_BATCHES pb
    JOIN PRODUCTS p ON pb.product_id = p.product_id
    ORDER BY pb.product_batch_id;
    """
    return _run_query(sql, columns=columns, empty_row=["No batches", "", "", "", ""])

def product_batches_for_product(product_id):
    sql = """
    SELECT product_batch_id, lot_number, production_date, plan_id, quantity_produced_units, expiration_date
    FROM PRODUCT_BATCHES
    WHERE product_id = ?
    ORDER BY production_date DESC, lot_number
    """
    conn = connect_to_db()
    if conn is None:
        return []
    try:
        cur = conn.cursor()
        cur.execute(sql, (product_id,))
        rows = cur.fetchall()
        conn.close()
        return rows
    except mariadb.Error:
        conn.close()
        return []

def ingredients_supplied():
    columns = ["Ingredient ID", "Ingredient Name", "Type"]
    sql = """
    SELECT ingredient_id, ingredient_name, type FROM INGREDIENTS ORDER BY ingredient_id;
    """
    return _run_query(sql, columns=columns, empty_row=["No ingredients", "", ""])

def supplier_formulations_list():
    columns = ["Formulation ID", "Supplier", "Ingredient", "Version", "Pack Size (oz)", "Price per Pack"]
    sql = """
    SELECT sf.formulation_id, s.supplier_name, i.ingredient_name, sf.version_no, sf.pack_size_oz, sf.price_per_pack
    FROM SUPPLIER_FORMULATIONS sf
    JOIN SUPPLIERS s ON sf.supplier_id = s.supplier_id
    JOIN INGREDIENTS i ON sf.ingredient_id = i.ingredient_id
    ORDER BY sf.formulation_id;
    """
    return _run_query(sql, columns=columns, empty_row=["No formulations", "", "", "", "", ""])

def ingredient_composition_list():
    columns = ["Parent Ingredient", "Child Ingredient", "Quantity Required (oz)"]
    sql = """
    SELECT pi.ingredient_name AS parent, ci.ingredient_name AS child, ic.quantity_required_oz
    FROM INGREDIENT_COMPOSITION ic
    JOIN INGREDIENTS pi ON ic.parent_ingredient_id = pi.ingredient_id
    JOIN INGREDIENTS ci ON ic.child_ingredient_id = ci.ingredient_id
    ORDER BY pi.ingredient_name, ci.ingredient_name;
    """
    return _run_query(sql, columns=columns, empty_row=["No compositions", "", ""])

def insert_product(product_number, product_name, category_id, manufacturer_id, standard_batch_units):
    sql = """
    INSERT INTO PRODUCTS (product_number, product_name, category_id, manufacturer_id, standard_batch_units)
    VALUES (?, ?, ?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (product_number, product_name, category_id, manufacturer_id, standard_batch_units))
        conn.commit()
        conn.close()
        return "Product added successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def insert_ingredient_batch(ingredient_batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date):
    sql = """
    INSERT INTO INGREDIENT_BATCHES (ingredient_batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (ingredient_batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date))
        conn.commit()
        conn.close()
        return "Ingredient batch added successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def insert_recipe_plan(manufacturer_id, product_id, version_number, created_by):
    sql = """
    INSERT INTO RECIPE_PLANS (manufacturer_id, product_id, version_number, created_by)
    VALUES (?, ?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (manufacturer_id, product_id, version_number, created_by))
        plan_id = cur.lastrowid
        conn.commit()
        conn.close()
        return f"Recipe plan added successfully, Plan ID: {plan_id}"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def insert_recipe_ingredient(plan_id, ingredient_id, quantity_required_oz):
    sql = """
    INSERT INTO RECIPE_INGREDIENTS (plan_id, ingredient_id, quantity_required_oz)
    VALUES (?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (plan_id, ingredient_id, quantity_required_oz))
        conn.commit()
        conn.close()
        return "Recipe ingredient added successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def record_ingredient_receipt(ingredient_id, supplier_id, batch_id, quantity_received_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date):
    import datetime
    exp_date = datetime.datetime.strptime(expiration_date, "%Y-%m-%d").date()
    today_plus_90 = datetime.date.today() + datetime.timedelta(days=90)
    if exp_date <= today_plus_90:
        return "Rejected: expiration date must be more than 90 days from today"
    lot_number = f"{ingredient_id}-{supplier_id}-{batch_id}"
    sql = """
    INSERT INTO INGREDIENT_BATCHES (ingredient_batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date, lot_number)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_received_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date, lot_number))
        conn.commit()
        conn.close()
        return f"Ingredient receipt recorded successfully, Lot: {lot_number}"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def create_product_batch(product_id, batch_id, produced_units, manufacturer_id):
    import datetime
    # Get standard_batch_units
    sql = "SELECT standard_batch_units FROM PRODUCTS WHERE product_id = ?"
    rows, _ = _run_query(sql, params=(product_id,), columns=[])
    if not rows or rows[0][0] == "No data":
        return "Product not found"
    standard_units = rows[0][0]
    if produced_units % standard_units != 0:
        return f"Produced units must be a multiple of {standard_units}"
    
    # Get BOM
    sql = "SELECT ri.ingredient_id, ri.quantity_required_oz FROM RECIPE_INGREDIENTS ri JOIN RECIPE_PLANS rp ON ri.plan_id = rp.plan_id WHERE rp.product_id = ?"
    bom_rows, _ = _run_query(sql, params=(product_id,), columns=[])
    if not bom_rows or bom_rows[0][0] == "No data":
        return "No BOM found for product"
    
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        total_cost = 0
        lot_number = f"{product_id}-{manufacturer_id}-{batch_id}"
        production_date = datetime.date.today()
        
        for ingredient_id, qty_req_oz in bom_rows:
            required_qty = qty_req_oz * (produced_units / standard_units)
            # Get available lots, FEFO
            sql = "SELECT lot_number, quantity_on_hand_oz, unit_cost_per_oz, expiration_date FROM INGREDIENT_BATCHES WHERE ingredient_id = ? AND quantity_on_hand_oz > 0 AND expiration_date > ? ORDER BY expiration_date"
            cur.execute(sql, (ingredient_id, production_date))
            lots = cur.fetchall()
            consumed = 0
            for lot_num, on_hand, cost, exp in lots:
                if consumed >= required_qty:
                    break
                consume_qty = min(on_hand, required_qty - consumed)
                # Update on_hand
                cur.execute("UPDATE INGREDIENT_BATCHES SET quantity_on_hand_oz = quantity_on_hand_oz - ? WHERE lot_number = ?", (consume_qty, lot_num))
                # Insert consumption
                extended_cost = consume_qty * cost
                cur.execute("INSERT INTO BATCH_CONSUMPTION (product_batch_id, ingredient_batch_id, quantity_consumed_oz, extended_cost_snapshot) VALUES (?, ?, ?, ?)", (lot_number, lot_num, consume_qty, extended_cost))
                total_cost += extended_cost
                consumed += consume_qty
            if consumed < required_qty:
                raise Exception(f"Not enough quantity for ingredient {ingredient_id}")
        
        # Insert product batch
        cur.execute("INSERT INTO PRODUCT_BATCHES (product_batch_id, product_id, manufacturer_id, lot_number, quantity_produced_units, production_date, total_cost) VALUES (?, ?, ?, ?, ?, ?, ?)", (batch_id, product_id, manufacturer_id, lot_number, produced_units, production_date, total_cost))
        conn.commit()
        conn.close()
        return f"Product batch created successfully, Lot: {lot_number}, Total Cost: {total_cost}"
    except Exception as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def on_hand_inventory():
    columns = ["Ingredient Name", "Lot Number", "On Hand (oz)", "Expiration Date"]
    sql = """
    SELECT i.ingredient_name, ib.lot_number, ib.quantity_on_hand_oz, ib.expiration_date
    FROM INGREDIENT_BATCHES ib
    JOIN INGREDIENTS i ON ib.ingredient_id = i.ingredient_id
    WHERE ib.quantity_on_hand_oz > 0
    ORDER BY i.ingredient_name, ib.expiration_date
    """
    return _run_query(sql, columns=columns, empty_row=["No inventory", "", "", ""])

def nearly_out_of_stock(threshold=100):
    columns = ["Ingredient Name", "Lot Number", "On Hand (oz)", "Expiration Date"]
    sql = """
    SELECT i.ingredient_name, ib.lot_number, ib.quantity_on_hand_oz, ib.expiration_date
    FROM INGREDIENT_BATCHES ib
    JOIN INGREDIENTS i ON ib.ingredient_id = i.ingredient_id
    WHERE ib.quantity_on_hand_oz > 0 AND ib.quantity_on_hand_oz < ?
    ORDER BY ib.quantity_on_hand_oz
    """
    return _run_query(sql, params=(threshold,), columns=columns, empty_row=["No nearly out items", "", "", ""])

def almost_expired(days=30):
    import datetime
    cutoff = datetime.date.today() + datetime.timedelta(days=days)
    columns = ["Ingredient Name", "Lot Number", "On Hand (oz)", "Expiration Date"]
    sql = """
    SELECT i.ingredient_name, ib.lot_number, ib.quantity_on_hand_oz, ib.expiration_date
    FROM INGREDIENT_BATCHES ib
    JOIN INGREDIENTS i ON ib.ingredient_id = i.ingredient_id
    WHERE ib.quantity_on_hand_oz > 0 AND ib.expiration_date <= ?
    ORDER BY ib.expiration_date
    """
    return _run_query(sql, columns=columns, empty_row=["No expiring items", "", "", ""])

def insert_ingredient(ingredient_name, type_):
    sql = """
    INSERT INTO INGREDIENTS (ingredient_name, type)
    VALUES (?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (ingredient_name, type_))
        conn.commit()
        conn.close()
        return "Ingredient added successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def insert_supplier_formulation(supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_date):
    sql = """
    INSERT INTO SUPPLIER_FORMULATIONS (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_date)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_date))
        conn.commit()
        conn.close()
        return "Formulation added successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def update_product(product_id, product_number, product_name, category_id, manufacturer_id, standard_batch_units):
    sql = """
    UPDATE PRODUCTS SET product_number = ?, product_name = ?, category_id = ?, manufacturer_id = ?, standard_batch_units = ?
    WHERE product_id = ?
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (product_number, product_name, category_id, manufacturer_id, standard_batch_units, product_id))
        conn.commit()
        conn.close()
        return "Product updated successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def products_for_dropdown():
    sql = "SELECT product_id, product_name FROM PRODUCTS ORDER BY product_id"
    rows, _ = _run_query(sql, columns=["id", "name"])
    return rows

def ingredients_for_dropdown():
    sql = "SELECT ingredient_id, ingredient_name FROM INGREDIENTS ORDER BY ingredient_id"
    rows, _ = _run_query(sql, columns=["id", "name"])
    return rows

def suppliers_for_dropdown():
    sql = "SELECT supplier_id, supplier_name FROM SUPPLIERS ORDER BY supplier_id"
    rows, _ = _run_query(sql, columns=["id", "name"])
    return rows

def formulations_for_dropdown():
    sql = "SELECT formulation_id, CONCAT(supplier_name, ' - ', ingredient_name, ' v', version_no) FROM SUPPLIER_FORMULATIONS sf JOIN SUPPLIERS s ON sf.supplier_id = s.supplier_id JOIN INGREDIENTS i ON sf.ingredient_id = i.ingredient_id ORDER BY formulation_id"
    rows, _ = _run_query(sql, columns=["id", "name"])
    return rows

def recipe_plans_for_dropdown():
    sql = "SELECT plan_id, product_name FROM RECIPE_PLANS rp JOIN PRODUCTS p ON rp.product_id = p.product_id ORDER BY plan_id"
    rows, _ = _run_query(sql, columns=["id", "name"])
    return rows

def product_ingredient_list_nested():
    columns = ["Product Name", "Ingredient Name", "Child Ingredient", "Quantity Required (oz)"]
    sql = """
    SELECT p.product_name, i.ingredient_name, ci.ingredient_name AS child, ri.quantity_required_oz
    FROM PRODUCTS p
    JOIN RECIPE_PLANS rp ON p.product_id = rp.product_id
    JOIN RECIPE_INGREDIENTS ri ON rp.plan_id = ri.plan_id
    JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
    LEFT JOIN INGREDIENT_COMPOSITION ic ON i.ingredient_id = ic.parent_ingredient_id
    LEFT JOIN INGREDIENTS ci ON ic.child_ingredient_id = ci.ingredient_id
    ORDER BY ri.quantity_required_oz DESC, p.product_name, i.ingredient_name
    """
    return _run_query(sql, columns=columns, empty_row=["No data", "", "", ""])

def flattened_ingredients_for_batch(lot_number):
    columns = [
        "Product",
        "Lot Number",
        "Ingredient",
        "Child Ingredient",
        "Qty per Standard Batch (oz)"
    ]
    sql = """
    SELECT
        p.product_name,
        pb.lot_number,
        i.ingredient_name AS ingredient_name,
        NULL AS child_ingredient,
        ROUND(ri.quantity_required_oz, 4) AS qty_std_batch
    FROM PRODUCT_BATCHES pb
    JOIN PRODUCTS p ON p.product_id = pb.product_id
    JOIN RECIPE_PLANS rp ON rp.product_id = pb.product_id AND rp.plan_id = pb.plan_id
    JOIN RECIPE_INGREDIENTS ri ON ri.plan_id = rp.plan_id
    JOIN INGREDIENTS i ON i.ingredient_id = ri.ingredient_id
    WHERE pb.lot_number = ?

    UNION ALL

    SELECT
        p.product_name,
        pb.lot_number,
        i.ingredient_name AS ingredient_name,
        ci.ingredient_name AS child_ingredient,
        ROUND(
            ri.quantity_required_oz * 
            (ic.quantity_required_oz / (
                SELECT SUM(ic2.quantity_required_oz)
                FROM INGREDIENT_COMPOSITION ic2
                WHERE ic2.parent_ingredient_id = i.ingredient_id
            )),
            4
        ) AS qty_std_batch
    FROM PRODUCT_BATCHES pb
    JOIN PRODUCTS p ON p.product_id = pb.product_id
    JOIN RECIPE_PLANS rp ON rp.product_id = pb.product_id AND rp.plan_id = pb.plan_id
    JOIN RECIPE_INGREDIENTS ri ON ri.plan_id = rp.plan_id
    JOIN INGREDIENTS i ON i.ingredient_id = ri.ingredient_id
    JOIN INGREDIENT_COMPOSITION ic ON i.ingredient_id = ic.parent_ingredient_id
    JOIN INGREDIENTS ci ON ic.child_ingredient_id = ci.ingredient_id
    WHERE pb.lot_number = ?
    ORDER BY 5 DESC, 3, 4
    """
    return _run_query(sql, params=(lot_number, lot_number), columns=columns,
                      empty_row=["Batch not found", "", "", "", ""])

def browse_products():
    columns = ["Manufacturer", "Category", "Product ID", "Product Number", "Product Name"]
    sql = """
    SELECT m.manufacturer_name, c.category_name, p.product_id, p.product_number, p.product_name
    FROM PRODUCTS p
    JOIN MANUFACTURERS m ON p.manufacturer_id = m.manufacturer_id
    JOIN CATEGORIES c ON p.category_id = c.category_id
    ORDER BY m.manufacturer_name, c.category_name, p.product_name
    """
    return _run_query(sql, columns=columns, empty_row=["No products", "", "", "", ""])

def batch_cost_summary(lot_number):
    columns = ["Total Cost", "Produced Units", "Cost per Unit"]
    sql = """
    SELECT pb.total_cost, pb.quantity_produced_units, pb.cost_per_unit
    FROM PRODUCT_BATCHES pb
    WHERE pb.lot_number = ?
    """
    return _run_query(sql, params=(lot_number,), columns=columns, empty_row=["Batch not found", "", ""])

def traceability(ingredient_id, lot_number, start_date, end_date):
    columns = ["Product Lot Number", "Product ID", "Product Name", "Manufacturer ID", "Production Date"]
    if ingredient_id:
        sql = """
        SELECT DISTINCT pb.lot_number, pb.product_id, p.product_name, pb.manufacturer_id, pb.production_date
        FROM PRODUCT_BATCHES pb
        JOIN BATCH_CONSUMPTION bc ON pb.lot_number = bc.product_batch_id
        JOIN INGREDIENT_BATCHES ib ON bc.ingredient_batch_id = ib.lot_number
        JOIN PRODUCTS p ON p.product_id = pb.product_id
        WHERE ib.ingredient_id = ?
        """
        params = (ingredient_id,)
    else:
        sql = """
        SELECT DISTINCT pb.lot_number, pb.product_id, p.product_name, pb.manufacturer_id, pb.production_date
        FROM PRODUCT_BATCHES pb
        JOIN BATCH_CONSUMPTION bc ON pb.lot_number = bc.product_batch_id
        JOIN INGREDIENT_BATCHES ib ON bc.ingredient_batch_id = ib.lot_number
        JOIN PRODUCTS p ON p.product_id = pb.product_id
        WHERE ib.lot_number = ?
        """
        params = (lot_number,)

    if start_date:
        sql += " AND pb.production_date >= ?"
        params = params + (start_date,)
    if end_date:
        sql += " AND pb.production_date <= ?"
        params = params + (end_date,)

    sql += " ORDER BY pb.production_date DESC"
    return _run_query(sql, params=params, columns=columns, empty_row=["No affected batches", "", "", "", ""])

def supplier_supplied_ingredients(supplier_id):
    columns = ["Supplier", "Ingredient ID", "Ingredient Name", "Type"]
    sql = """
    SELECT s.supplier_name, i.ingredient_id, i.ingredient_name, i.type
    FROM SUPPLIERS s
    JOIN SUPPLIER_FORMULATIONS sf ON sf.supplier_id = s.supplier_id
    JOIN INGREDIENTS i ON i.ingredient_id = sf.ingredient_id
    WHERE s.supplier_id = ?
    GROUP BY s.supplier_name, i.ingredient_id, i.ingredient_name, i.type
    ORDER BY i.ingredient_name
    """
    return _run_query(sql, params=(supplier_id,), columns=columns, empty_row=["No ingredients supplied", "", "", ""])

def get_recipe_plans_for_manufacturer(manufacturer_id):
    sql = """
    SELECT rp.plan_id, p.product_name, rp.version_number, rp.is_active
    FROM RECIPE_PLANS rp
    JOIN PRODUCTS p ON rp.product_id = p.product_id
    WHERE rp.manufacturer_id = ?
    ORDER BY rp.plan_id DESC
    """
    rows, _ = _run_query(sql, params=(manufacturer_id,), columns=["plan_id", "product_name", "version", "active"])
    return rows

def get_recipe_plans_for_product(product_id):
    sql = """
    SELECT rp.plan_id, rp.version_number
    FROM RECIPE_PLANS rp
    WHERE rp.product_id = ?
    ORDER BY rp.version_number DESC
    """
    rows, _ = _run_query(sql, params=(product_id,), columns=["plan_id", "version"])
    return rows

def compare_products_for_dnc(product_id_a, plan_id_a, product_id_b, plan_id_b):
    columns = ["Offending Ingredient A", "Offending Ingredient B"]
    sql = """
    SELECT i1.ingredient_name AS offending_a, i2.ingredient_name AS offending_b
    FROM DO_NOT_COMBINE d
    JOIN (
        SELECT DISTINCT material_id
        FROM v_product_bom_flat
        WHERE product_id = ? AND plan_id = ?
    ) AS A ON A.material_id = d.ingredient_id_a
    JOIN (
        SELECT DISTINCT material_id
        FROM v_product_bom_flat
        WHERE product_id = ? AND plan_id = ?
    ) AS B ON B.material_id = d.ingredient_id_b
    JOIN INGREDIENTS i1 ON i1.ingredient_id = d.ingredient_id_a
    JOIN INGREDIENTS i2 ON i2.ingredient_id = d.ingredient_id_b
    """
    return _run_query(sql, params=(product_id_a, plan_id_a, product_id_b, plan_id_b), columns=columns, empty_row=["No incompatibilities found", ""])

def get_dnc_pairs():
    sql = """
    SELECT i1.ingredient_name, i2.ingredient_name
    FROM DO_NOT_COMBINE d
    JOIN INGREDIENTS i1 ON d.ingredient_id_a = i1.ingredient_id
    JOIN INGREDIENTS i2 ON d.ingredient_id_b = i2.ingredient_id
    ORDER BY i1.ingredient_name, i2.ingredient_name
    """
    rows, _ = _run_query(sql, columns=["ingredient_a", "ingredient_b"])
    return rows

def add_dnc_pair(ingredient_id_a, ingredient_id_b):
    sql = """
    INSERT INTO DO_NOT_COMBINE (ingredient_id_a, ingredient_id_b, created_date)
    VALUES (?, ?, CURDATE())
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (min(ingredient_id_a, ingredient_id_b), max(ingredient_id_a, ingredient_id_b)))
        conn.commit()
        conn.close()
        return "OK"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def remove_dnc_pair(ingredient_name_a, ingredient_name_b):
    sql = """
    DELETE d FROM DO_NOT_COMBINE d
    JOIN INGREDIENTS i1 ON d.ingredient_id_a = i1.ingredient_id
    JOIN INGREDIENTS i2 ON d.ingredient_id_b = i2.ingredient_id
    WHERE (i1.ingredient_name = ? AND i2.ingredient_name = ?)
       OR (i1.ingredient_name = ? AND i2.ingredient_name = ?)
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (ingredient_name_a, ingredient_name_b, ingredient_name_b, ingredient_name_a))
        conn.commit()
        conn.close()
        return "OK"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def update_ingredient(ingredient_id, ingredient_name, ingredient_type):
    sql = """
    UPDATE INGREDIENTS
    SET ingredient_name = ?, type = ?
    WHERE ingredient_id = ?
    """
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.execute(sql, (ingredient_name, ingredient_type, ingredient_id))
        conn.commit()
        conn.close()
        return "Ingredient updated successfully"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def get_available_lots_for_ingredient(ingredient_id, manufacturer_id=None):
    """Get available ingredient lots for a manufacturer, ordered by expiration date (FEFO)"""
    columns = ["Lot Number", "On Hand (oz)", "Expiration Date", "Unit Cost"]
    sql = """
    SELECT ib.lot_number, ib.quantity_on_hand_oz, ib.expiration_date, ib.unit_cost_per_oz
    FROM INGREDIENT_BATCHES ib
    WHERE ib.ingredient_id = ? AND ib.quantity_on_hand_oz > 0
    ORDER BY ib.expiration_date ASC
    """
    return _run_query(sql, params=(ingredient_id,), columns=columns, empty_row=["No lots available", "", "", ""])

def get_product_bom_for_batch(product_id, produced_units):
    """Get BOM with scaled quantities for batch production"""
    columns = ["Ingredient ID", "Ingredient Name", "Required Quantity (oz)"]
    sql = """
    SELECT ri.ingredient_id, i.ingredient_name, ri.quantity_required_oz * (? / p.standard_batch_units) as scaled_qty
    FROM RECIPE_INGREDIENTS ri
    JOIN RECIPE_PLANS rp ON ri.plan_id = rp.plan_id
    JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
    JOIN PRODUCTS p ON rp.product_id = p.product_id
    WHERE rp.product_id = ? AND rp.is_active = TRUE
    ORDER BY i.ingredient_name
    """
    return _run_query(sql, params=(produced_units, product_id), columns=columns, empty_row=["No BOM found", "", ""])

def add_supplier_formulation(supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_start, effective_end):
    """Add a new supplier formulation for an ingredient"""
    conn = connect_to_db()
    if not conn:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        sql = """
        INSERT INTO SUPPLIER_FORMULATIONS 
        (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_start, effective_end)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        print(f"DEBUG: Inserting formulation - supplier_id={supplier_id}, ingredient_id={ingredient_id}, version={version_no}, pack_size={pack_size_oz}, price={price_per_pack}, effective_start={effective_start}, effective_end={effective_end}")
        cur.execute(sql, (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack, effective_start, effective_end))
        conn.commit()
        print(f"DEBUG: Formulation inserted successfully for ingredient {ingredient_id}")
        conn.close()
        return "OK"
    except Exception as e:
        print(f"DEBUG: Error inserting formulation: {str(e)}")
        conn.close()
        return str(e)

def create_ingredient(name, ingredient_type):
    """Create a new ingredient and return its ID"""
    conn = connect_to_db()
    if not conn:
        return "Error: Failed to connect to DB"
    try:
        cur = conn.cursor()
        sql = "INSERT INTO INGREDIENTS (ingredient_name, type) VALUES (?, ?)"
        cur.execute(sql, (name, ingredient_type))
        conn.commit()
        ingredient_id = cur.lastrowid
        conn.close()
        return ingredient_id
    except Exception as e:
        conn.close()
        return f"Error: {str(e)}"

def add_ingredient_composition(parent_id, child_id, quantity):
    """Add a composition relationship for compound ingredients"""
    conn = connect_to_db()
    if not conn:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        sql = "INSERT INTO INGREDIENT_COMPOSITION (parent_ingredient_id, child_ingredient_id, quantity_required_oz) VALUES (?, ?, ?)"
        cur.execute(sql, (parent_id, child_id, quantity))
        conn.commit()
        conn.close()
        return "OK"
    except Exception as e:
        conn.close()
        return str(e)

def add_supplier_formulation_materials(supplier_id, ingredient_id, material_id, quantity):
    """Add materials to a supplier formulation for compound ingredients"""
    conn = connect_to_db()
    if not conn:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        # Get the formulation_id for this supplier and ingredient
        sql_get_form = "SELECT formulation_id FROM SUPPLIER_FORMULATIONS WHERE supplier_id = ? AND ingredient_id = ? ORDER BY formulation_id DESC LIMIT 1"
        cur.execute(sql_get_form, (supplier_id, ingredient_id))
        row = cur.fetchone()
        if not row:
            conn.close()
            return "Formulation not found"
        
        formulation_id = row[0]
        sql = "INSERT INTO SUPPLIER_FORMULATION_MATERIALS (formulation_id, ingredient_id, quantity_oz) VALUES (?, ?, ?)"
        cur.execute(sql, (formulation_id, material_id, quantity))
        conn.commit()
        conn.close()
        return "OK"
    except Exception as e:
        conn.close()
        return str(e)

def create_ingredient_batch(batch_id, ingredient_id, supplier_id, quantity_oz, unit_cost_per_oz, intake_date, expiration_date, formulation_id=None):
    """Create a new ingredient batch (ingest) with validation.

    Inserts a row into INGREDIENT_BATCHES with:
      ingredient_batch_id = batch_id (e.g., Bxxxx)
      lot_number = <ingredientId>-<supplierId>-<batchId>

    Validations:
      - expiration_date >= intake_date + 90 days
      - ingredient exists
    On success, quantity_on_hand_oz is set to quantity_received_oz.
    """
    conn = connect_to_db()
    if not conn:
        return "Failed to connect to DB"
    try:
        from datetime import datetime, timedelta

        # Parse dates
        intake_dt = datetime.strptime(intake_date, "%Y-%m-%d")
        exp_dt = datetime.strptime(expiration_date, "%Y-%m-%d")

        # Validate expiration is at least 90 days after intake
        min_exp = intake_dt + timedelta(days=90)
        if exp_dt < min_exp:
            return f"Error: Expiration date must be at least 90 days after intake date (minimum: {min_exp.strftime('%Y-%m-%d')})"

        cur = conn.cursor()

        # Validate ingredient exists
        cur.execute("SELECT ingredient_id FROM INGREDIENTS WHERE ingredient_id = ?", (ingredient_id,))
        if not cur.fetchone():
            conn.close()
            return "Error: Invalid ingredient ID"

        # Build lot number
        lot_number = f"{ingredient_id}-{supplier_id}-{batch_id}"

        # Insert batch using the same columns as record_ingredient_receipt
        sql = """
        INSERT INTO INGREDIENT_BATCHES (ingredient_batch_id, ingredient_id, supplier_id, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz, formulation_id, received_date, expiration_date, lot_number)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        cur.execute(sql, (batch_id, ingredient_id, supplier_id, quantity_oz, quantity_oz, unit_cost_per_oz, formulation_id, intake_date, expiration_date, lot_number))
        conn.commit()
        conn.close()
        return f"Ingredient receipt recorded successfully, Lot: {lot_number}"
    except ValueError as e:
        conn.close()
        return f"Error: Invalid date format. Use YYYY-MM-DD"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"
    except Exception as e:
        conn.close()
        return f"Error: {str(e)}"

def sp_recipe_plan_update(p_plan_id, p_json_items, p_new_version):
    """Update a recipe plan. If p_new_version is True, creates a new plan version."""
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        json_str = json.dumps(p_json_items) if p_json_items else None
        cur.callproc('sp_recipe_plan_update', (p_plan_id, json_str, p_new_version))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.commit()
        conn.close()
        return rows
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def sp_recipe_plan_set_active(p_product_id, p_plan_id):
    """Set a recipe plan as the active plan for a product."""
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        cur = conn.cursor()
        cur.callproc('sp_recipe_plan_set_active', (p_product_id, p_plan_id))
        conn.commit()
        conn.close()
        return "OK"
    except mariadb.Error as e:
        conn.rollback()
        conn.close()
        return f"Error: {e}"

def q_recipe_plan_items(p_plan_id):
    """Get all ingredients in a recipe plan."""
    columns = ["Ingredient ID", "Ingredient Name", "Quantity Required (oz)"]
    conn = connect_to_db()
    if conn is None:
        return [], columns
    try:
        cur = conn.cursor()
        cur.callproc('q_recipe_plan_items', (p_plan_id,))
        rows = []
        for res in cur.stored_results():
            rows = res.fetchall()
        conn.close()
        if not rows:
            return [("No data",)], columns
        return rows, columns
    except mariadb.Error as e:
        conn.close()
        return [(f"Error: {e}",)], columns