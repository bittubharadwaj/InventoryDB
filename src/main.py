# single import & theme block
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
from db import connect_to_db
import sys
import json
import os
import bcrypt
import time

# ---------------------
# Theme
# ---------------------
BG_COLOR = "#FFFFFF"      # background
BOX_COLOR = "#FFFFFF"     # frame box
BTN_COLOR = "#346D50"     # button color
TXT_COLOR = "#333333"     # text

# ---------------------
# DB-backed users
# ---------------------
CURRENT_USER = None

USER_TABLE_NOTICE = "APP_USERS table must exist. Run sql/create_users_table.sql and then migrate_users.py to import legacy users.json"

def get_user_from_db(username):
    conn = connect_to_db()
    if conn is None:
        return None
    cur = conn.cursor()
    try:
        cur.execute("SELECT username, password_hash, role, manufacturer_id, supplier_id FROM APP_USERS WHERE username = ?", (username,))
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        return {
            "username": row[0],
            "password_hash": row[1],
            "role": row[2],
            "manufacturer_id": row[3],
            "supplier_id": row[4]
        }
    except Exception:
        conn.close()
        return None

def create_user_in_db(username, plain_password, role, entity_id=None):
    conn = connect_to_db()
    if conn is None:
        return "Failed to connect to DB"
    try:
        pw_hash = bcrypt.hashpw(plain_password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        manufacturer_id = entity_id if role == 'Manufacturer' else None
        supplier_id = entity_id if role == 'Supplier' else None
        cur = conn.cursor()
        cur.execute("INSERT INTO APP_USERS (username, password_hash, role, manufacturer_id, supplier_id) VALUES (?, ?, ?, ?, ?)", (username, pw_hash, role, manufacturer_id, supplier_id))
        conn.commit()
        conn.close()
        return "User created"
    except Exception as e:
        try:
            conn.rollback()
            conn.close()
        except Exception:
            pass
        return f"Error: {e}"

# ---------------------
# Utility
# ---------------------
def center_window(win, width=420, height=340):
    """Center window on screen"""
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = (screen_w - width) // 2
    y = (screen_h - height) // 2
    win.geometry(f"{width}x{height}+{x}+{y}")

def generate_batch_id():
    """Generate a short batch id in format Bxxxx where x are digits."""
    # Use milliseconds-based entropy and mod 10000 to produce 4 digits
    return f"B{int(time.time() * 1000) % 10000:04d}"

def open_main(user_or_role):
    root.destroy()
    # role may be a simple string in older callers; keep compatibility
    # Accept either the role string or a user dict; main_gui expects a role string
    if isinstance(user_or_role, dict):
        role = user_or_role.get("role")
    else:
        role = user_or_role
    main_gui(role)

# ---------------------
# Auth Logic
# ---------------------
def handle_login():
    username = login_username.get().strip()
    password = login_password.get().strip()

    if not username or not password:
        messagebox.showwarning("Missing Info", "Please enter both username and password.")
        return

    user = get_user_from_db(username)
    if user is None:
        messagebox.showerror("Invalid", "Incorrect username or password.")
        return

    pw_hash = user.get('password_hash')
    if not pw_hash:
        messagebox.showerror("Invalid", "User record malformed (no password hash).")
        return

    try:
        if bcrypt.checkpw(password.encode('utf-8'), pw_hash.encode('utf-8')):
            # set global current user
            global CURRENT_USER
            CURRENT_USER = {"username": username, "role": user.get('role'), "manufacturer_id": user.get('manufacturer_id'), "supplier_id": user.get('supplier_id')}
            messagebox.showinfo("Login Success", f"Welcome {username} ({user.get('role')})!")
            open_main(CURRENT_USER)
        else:
            messagebox.showerror("Invalid", "Incorrect username or password.")
    except Exception as e:
        messagebox.showerror("Error", f"Authentication error: {e}")

def handle_signup():
    username = signup_username.get().strip()
    password = signup_password.get().strip()
    role = role_var.get()
    entity_val = signup_entity.get().strip()

    if not username or not password or not role:
        messagebox.showwarning("Missing Info", "Please fill out all fields and select a role.")
        return

    # create user in DB
    try:
        entity_id = int(entity_val) if entity_val != "" else None
    except ValueError:
        messagebox.showerror("Invalid", "Entity ID must be a number or left blank.")
        return

    res = create_user_in_db(username, password, role, entity_id)
    if res == "User created":
        messagebox.showinfo("Success", "Signup successful! Please login.")
        show_login()
    else:
        messagebox.showerror("Error", res)

# ---------------------
# GUI Setup
# ---------------------
root = tk.Tk()
root.title("User Authentication")
root.configure(bg=BG_COLOR)
center_window(root)

# ------------- LOGIN FRAME -------------
login_frame = tk.Frame(root, bg=BOX_COLOR, bd=2, relief="ridge", highlightbackground="#ffffff", highlightthickness=2)
login_frame.place(relx=0.5, rely=0.5, anchor="center", width=350, height=280)

tk.Label(login_frame, text="Login", bg=BOX_COLOR, fg=TXT_COLOR,
         font=("Segoe UI", 18, "bold")).pack(pady=10)

tk.Label(login_frame, text="Username", bg=BOX_COLOR, fg=TXT_COLOR).pack()
login_username = tk.Entry(login_frame, width=28)
login_username.pack(pady=3)

tk.Label(login_frame, text="Password", bg=BOX_COLOR, fg=TXT_COLOR).pack()
login_password = tk.Entry(login_frame, show="*", width=28)
login_password.pack(pady=3)

tk.Button(login_frame, text="Login", bg=BTN_COLOR, fg="white",
          activebackground="#346D50", activeforeground="white",
          font=("Segoe UI", 10, "bold"), command=handle_login).pack(pady=10)

tk.Button(login_frame, text="No account? Sign up", bg=BOX_COLOR, fg="#444",
          activeforeground="#111", borderwidth=0,
          command=lambda: show_signup()).pack()

# ------------- SIGNUP FRAME -------------
signup_frame = tk.Frame(root, bg=BOX_COLOR, bd=2, relief="ridge", highlightbackground="#346D50", highlightthickness=2)

tk.Label(signup_frame, text="Sign Up", bg=BOX_COLOR, fg=TXT_COLOR,
         font=("Segoe UI", 18, "bold")).pack(pady=10)

tk.Label(signup_frame, text="Username", bg=BOX_COLOR, fg=TXT_COLOR).pack()
signup_username = tk.Entry(signup_frame, width=28)
signup_username.pack(pady=3)

tk.Label(signup_frame, text="Password", bg=BOX_COLOR, fg=TXT_COLOR).pack()
signup_password = tk.Entry(signup_frame, show="*", width=28)
signup_password.pack(pady=3)

tk.Label(signup_frame, text="Role", bg=BOX_COLOR, fg=TXT_COLOR).pack(pady=(5,0))
role_var = tk.StringVar(value="")
role_dropdown = tk.OptionMenu(signup_frame, role_var, "", "Manufacturer", "Supplier", "Viewer")  # blank first
role_dropdown.config(bg="#346D50", highlightthickness=0)
role_dropdown.pack()

tk.Label(signup_frame, text="Entity ID (optional)", bg=BOX_COLOR, fg=TXT_COLOR).pack(pady=(5,0))
signup_entity = tk.Entry(signup_frame, width=28)
signup_entity.pack(pady=3)

tk.Button(signup_frame, text="Sign Up", bg=BTN_COLOR, fg="white",
          activebackground="#346D50", activeforeground="white",
          font=("Segoe UI", 10, "bold"), command=handle_signup).pack(pady=10)

tk.Button(signup_frame, text="Already have an account? Login", bg=BOX_COLOR,
          fg="#444", borderwidth=0,
          activeforeground="#111",
          command=lambda: show_login()).pack()

# ---------------------
# Frame Switch
# ---------------------
def show_signup():
    login_frame.place_forget()
    signup_frame.place(relx=0.5, rely=0.5, anchor="center", width=350, height=320)

def show_login():
    signup_frame.place_forget()
    login_frame.place(relx=0.5, rely=0.5, anchor="center", width=350, height=280)

# ---------------------
# Launch Auth
# ---------------------
show_login()

import db as queries

# ------------------------------
# THEME COLORS
# ------------------------------
TABLE_ALT1 = "#F9F9F9"
TABLE_ALT2 = "#FFFFFF"
HEADING_COLOR = "#346D50"

# ------------------------------
# GUI Helpers
# ------------------------------
def clear_frame(frame):
    """Destroy all widgets in a frame."""
    for widget in frame.winfo_children():
        widget.destroy()

def show_table(frame, data, columns=None):
    """Display query results in a scrollable Treeview table."""
    clear_frame(frame)

    if not data:
        tk.Label(frame, text="No data available.", font=("Segoe UI", 12), bg=BG_COLOR, fg=TXT_COLOR).pack(pady=10)
        return

    # Derive column names if not provided
    if not columns:
        if isinstance(data[0], dict):
            columns = list(data[0].keys())
            data = [list(d.values()) for d in data]
        else:
            columns = [f"Col {i+1}" for i in range(len(data[0]))]

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview",
                    background=TABLE_ALT2,
                    fieldbackground=TABLE_ALT2,
                    font=("Segoe UI", 11))
    style.configure("Treeview.Heading",
                    font=("Segoe UI", 12, "bold"),
                    background=BTN_COLOR,
                    foreground="white")
    style.map("Treeview", background=[('selected', '#CCE7CC')])

    # Create frame with scrollbars
    table_frame = tk.Frame(frame, bg=BG_COLOR)
    table_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

    vsb = tk.Scrollbar(table_frame, orient="vertical")
    hsb = tk.Scrollbar(table_frame, orient="horizontal")
    tree = ttk.Treeview(table_frame, columns=columns, show="headings",
                        yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    vsb.config(command=tree.yview)
    hsb.config(command=tree.xview)
    vsb.pack(side="right", fill="y")
    hsb.pack(side="bottom", fill="x")
    tree.pack(fill=tk.BOTH, expand=True)

    for col in columns:
        tree.heading(col, text=col)
        tree.column(col, anchor="center", width=150)

    for i, row in enumerate(data):
        tree.insert("", "end", values=row, tags=('even' if i % 2 == 0 else 'odd',))

    tree.tag_configure('even', background=TABLE_ALT1)
    tree.tag_configure('odd', background=TABLE_ALT2)

def add_product_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers with an assigned manufacturer can add products.")
        return
    dialog = tk.Toplevel()
    dialog.title("Add Product")
    dialog.geometry("400x300")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Product Number:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    prod_num = tk.Entry(dialog)
    prod_num.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Product Name:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    prod_name = tk.Entry(dialog)
    prod_name.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Category ID:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5)
    cat_id = tk.Entry(dialog)
    cat_id.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Manufacturer ID:", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5)
    mfg_id = tk.Entry(dialog)
    mfg_id.insert(0, str(CURRENT_USER['manufacturer_id']))  # prefill
    mfg_id.grid(row=3, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Standard Batch Units:", bg=BG_COLOR).grid(row=4, column=0, padx=10, pady=5)
    units = tk.Entry(dialog)
    units.grid(row=4, column=1, padx=10, pady=5)

    def submit():
        try:
            res = queries.insert_product(prod_num.get(), prod_name.get(), int(cat_id.get()), int(mfg_id.get()), int(units.get()))
            tk.messagebox.showinfo("Result", res)
            dialog.destroy()
            show_table(frame, *queries.products_list())
        except ValueError as e:
            tk.messagebox.showerror("Error", f"Invalid input: {e}")

    tk.Button(dialog, text="Add Product", bg=BTN_COLOR, fg="white", command=submit).grid(row=5, column=0, columnspan=2, pady=10)

# ------------------------------
# Role Menus
# ------------------------------
def manufacturer_menu(frame):
    clear_frame(frame)
    tk.Label(frame, text="Manufacturer Options", font=("Segoe UI", 16, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(pady=10)

    # Products submenu
    products_frame = tk.Frame(frame, bg=BG_COLOR)
    products_frame.pack(pady=5)
    tk.Label(products_frame, text="Products", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w")
    tk.Button(products_frame, text="Create Product", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: create_product_dialog(frame)).pack(pady=2)
    tk.Button(products_frame, text="Update Product", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: update_product_dialog(frame)).pack(pady=2)
    tk.Button(products_frame, text="Recipe Plans", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: recipe_plans_menu(frame)).pack(pady=2)

    # Production submenu
    production_frame = tk.Frame(frame, bg=BG_COLOR)
    production_frame.pack(pady=5)
    tk.Label(production_frame, text="Production", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w")
    tk.Button(production_frame, text="Create Product Batch", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: create_product_batch_dialog(frame)).pack(pady=2)

    # Reports submenu
    reports_frame = tk.Frame(frame, bg=BG_COLOR)
    reports_frame.pack(pady=5)
    tk.Label(reports_frame, text="Reports", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w")
    tk.Button(reports_frame, text="On-Hand Inventory", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.on_hand_inventory())).pack(pady=2)
    tk.Button(reports_frame, text="Nearly Out of Stock", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.nearly_out_of_stock())).pack(pady=2)
    tk.Button(reports_frame, text="Almost Expired", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.almost_expired())).pack(pady=2)
    tk.Button(reports_frame, text="Batch Cost Summary", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: batch_cost_summary_dialog(frame)).pack(pady=2)

    # Traceability (Grad)
    tk.Button(frame, text="Recall & Traceability", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: traceability_dialog(frame)).pack(pady=10)

def supplier_menu(frame):
    clear_frame(frame)
    tk.Label(frame, text="Supplier Options", font=("Segoe UI", 16, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(pady=10)

    # Section 1: Ingredients Supplied
    supplied_frame = tk.Frame(frame, bg=BG_COLOR, bd=2, relief="ridge")
    supplied_frame.pack(fill=tk.BOTH, expand=False, padx=30, pady=10)
    
    tk.Label(supplied_frame, text="Ingredients Supplied", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=15, pady=(10, 5))
    tk.Label(supplied_frame, text="Maintain the set of ingredient types this supplier can provide",
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#555555").pack(anchor="w", padx=15, pady=(0, 5))
    
    tk.Button(supplied_frame, text="Manage Ingredients Supplied", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: manage_ingredients_supplied_dialog(frame)).pack(padx=15, pady=(4, 10))

    # Section 2: Ingredients
    ingredients_frame = tk.Frame(frame, bg=BG_COLOR, bd=2, relief="ridge")
    ingredients_frame.pack(fill=tk.BOTH, expand=False, padx=30, pady=10)
    
    tk.Label(ingredients_frame, text="Ingredients", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=15, pady=(10, 5))
    tk.Label(ingredients_frame, text="Define atomic/compound ingredients with materials and pricing",
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#555555").pack(anchor="w", padx=15, pady=(0, 5))
    
    tk.Button(ingredients_frame, text="Add New Ingredient", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: add_new_ingredient_dialog(frame)).pack(pady=4, padx=15)
    tk.Button(ingredients_frame, text="Update Ingredient", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: update_ingredient_dialog(frame)).pack(pady=4, padx=15)
    tk.Button(ingredients_frame, text="Do-Not-Combine List", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: dnc_management_dialog(frame)).pack(padx=15, pady=(4, 10))

    # Section 3: Inventory
    inventory_frame = tk.Frame(frame, bg=BG_COLOR, bd=2, relief="ridge")
    inventory_frame.pack(fill=tk.BOTH, expand=False, padx=30, pady=10)
    
    tk.Label(inventory_frame, text="Inventory", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=15, pady=(10, 5))
    tk.Label(inventory_frame, text="Record ingredient batches with lot format <ingredientId>-<supplierId>-<batchId>",
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#555555").pack(anchor="w", padx=15, pady=(0, 5))
    
    tk.Button(inventory_frame, text="Receive Ingredient Batch", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: create_ingredient_batch_dialog(frame)).pack(padx=15, pady=(4, 10))

def viewer_menu(frame):
    clear_frame(frame)
    tk.Label(frame, text="Viewer Options", font=("Segoe UI", 16, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(pady=10)

    general_frame = tk.Frame(frame, bg=BG_COLOR, bd=2, relief="ridge")
    general_frame.pack(fill=tk.BOTH, expand=False, padx=30, pady=10)

    tk.Label(general_frame, text="General", font=("Segoe UI", 14, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=15, pady=(10, 5))

    tk.Button(general_frame, text="Browse Products", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.browse_products())).pack(pady=4)

    product_frame = tk.Frame(general_frame, bg=BG_COLOR, bd=1, relief="groove")
    product_frame.pack(fill=tk.BOTH, expand=False, padx=20, pady=10)

    tk.Label(product_frame, text="Product", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(8, 4))

    product_batch_frame = tk.Frame(product_frame, bg=BG_COLOR, bd=1, relief="groove")
    product_batch_frame.pack(fill=tk.BOTH, expand=False, padx=20, pady=6)

    tk.Label(product_batch_frame, text="Product_Batch", font=("Segoe UI", 11, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(6, 2))
    tk.Label(product_batch_frame,
             text="Path: General → Product → Product_Batch → Ingredient List",
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#555555").pack(anchor="w", padx=10, pady=(0, 6))
    tk.Button(product_batch_frame, text="Ingredient List", bg=BTN_COLOR, fg="white", width=25,
              font=("Segoe UI", 10, "bold"),
              command=lambda: viewer_product_batch_ingredient_dialog(frame)).pack(pady=(0, 10))

    compare_frame = tk.Frame(general_frame, bg=BG_COLOR, bd=1, relief="groove")
    compare_frame.pack(fill=tk.BOTH, expand=False, padx=20, pady=10)

    tk.Label(compare_frame, text="Compare Products (Grad)", font=("Segoe UI", 12, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(6, 4))
    tk.Button(compare_frame, text="Compare Products", bg=BTN_COLOR, fg="white", width=30,
              font=("Segoe UI", 10, "bold"),
              command=lambda: compare_products_dialog(frame)).pack(pady=(0, 10))
    
def view_queries_menu(frame):
    clear_frame(frame)
    tk.Label(frame, text="View Queries", font=("Segoe UI", 16, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).pack(pady=10)

    button_area = tk.Frame(frame, bg=BG_COLOR)
    button_area.pack(pady=10)

    tk.Button(button_area, text="1. Last Batch Ingredients", bg=BTN_COLOR, fg="white", width=40,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.last_batch_ingredients())).pack(pady=4)

    tk.Button(button_area, text="2. Supplier Spend by Manufacturer", bg=BTN_COLOR, fg="white", width=40,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.supplier_spend_by_manufacturer())).pack(pady=4)

    tk.Button(button_area, text="3. Product Unit Cost", bg=BTN_COLOR, fg="white", width=40,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.product_unit_cost())).pack(pady=4)

    tk.Button(button_area, text="4. Conflicting Ingredients", bg=BTN_COLOR, fg="white", width=40,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.conflicting_ingredients())).pack(pady=4)

    tk.Button(button_area, text="5. Manufacturers Not Supplied by Supplier B", bg=BTN_COLOR, fg="white", width=40,
              font=("Segoe UI", 10, "bold"),
              command=lambda: show_table(frame, *queries.manufacturers_not_supplied_by_supplier())).pack(pady=4)




def add_ingredient_batch_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers with an assigned supplier can add ingredient batches.")
        return
    dialog = tk.Toplevel()
    dialog.title("Add Ingredient Batch")
    dialog.geometry("500x400")
    dialog.config(bg=BG_COLOR)

    fields = [
        ("Batch ID", ""),
        ("Ingredient ID", ""),
        ("Supplier ID", str(CURRENT_USER['supplier_id'])),  # prefill with current supplier
        
        ("Quantity Received (oz)", ""),
        ("Quantity On Hand (oz)", ""),
        ("Unit Cost per oz", ""),
        ("Formulation ID", ""),
        ("Received Date (YYYY-MM-DD)", ""),
        ("Expiration Date (YYYY-MM-DD)", "")
    ]

    entries = {}
    for i, (label, default) in enumerate(fields):
        tk.Label(dialog, text=label + ":", bg=BG_COLOR).grid(row=i, column=0, padx=10, pady=5, sticky="e")
        entry = tk.Entry(dialog)
        entry.insert(0, default)
        entry.grid(row=i, column=1, padx=10, pady=5)
        entries[label] = entry

    def submit():
        try:
            result = queries.insert_ingredient_batch(
                entries["Batch ID"].get(),
                int(entries["Ingredient ID"].get()),
                int(entries["Supplier ID"].get()),
                
                float(entries["Quantity Received (oz)"].get()),
                float(entries["Quantity On Hand (oz)"].get()),
                float(entries["Unit Cost per oz"].get()),
                int(entries["Formulation ID"].get()) if entries["Formulation ID"].get() else None,
                entries["Received Date (YYYY-MM-DD)"].get(),
                entries["Expiration Date (YYYY-MM-DD)"].get()
            )
            tk.messagebox.showinfo("Result", result)
            dialog.destroy()
            show_table(frame, *queries.ingredient_batches_list())  # Refresh table
        except ValueError as e:
            tk.messagebox.showerror("Error", f"Invalid input: {e}")

    tk.Button(dialog, text="Add Batch", bg=BTN_COLOR, fg="white", command=submit).grid(row=len(fields), column=0, columnspan=2, pady=10)

def create_product_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers with an assigned manufacturer can create products.")
        return
    dialog = tk.Toplevel()
    dialog.title("Create Product")
    dialog.geometry("400x300")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Product Number:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5, sticky="e")
    product_number_entry = tk.Entry(dialog)
    product_number_entry.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Product Name:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5, sticky="e")
    product_name_entry = tk.Entry(dialog)
    product_name_entry.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Category ID:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5, sticky="e")
    category_id_entry = tk.Entry(dialog)
    category_id_entry.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Manufacturer ID:", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5, sticky="e")
    manufacturer_id_entry = tk.Entry(dialog)
    manufacturer_id_entry.insert(0, str(CURRENT_USER['manufacturer_id']))  # prefill with current manufacturer
    manufacturer_id_entry.config(state='readonly')  # read-only, assigned automatically
    manufacturer_id_entry.grid(row=3, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Standard Batch Units:", bg=BG_COLOR).grid(row=4, column=0, padx=10, pady=5, sticky="e")
    batch_units_entry = tk.Entry(dialog)
    batch_units_entry.grid(row=4, column=1, padx=10, pady=5)

    def submit():
        try:
            product_number = product_number_entry.get().strip()
            product_name = product_name_entry.get().strip()
            category_id = category_id_entry.get().strip()
            standard_batch_units = batch_units_entry.get().strip()

            if not product_number or not product_name or not category_id or not standard_batch_units:
                tk.messagebox.showerror("Error", "All fields are required.")
                return

            result = queries.insert_product(
                product_number,
                product_name,
                int(category_id),
                CURRENT_USER['manufacturer_id'],
                int(standard_batch_units)
            )
            tk.messagebox.showinfo("Success", result)
            dialog.destroy()
            show_table(frame, *queries.products_list())
        except ValueError as e:
            tk.messagebox.showerror("Error", f"Invalid input: {e}")

    tk.Button(dialog, text="Create Product", bg=BTN_COLOR, fg="white", command=submit).grid(row=5, column=0, columnspan=2, pady=10)

def update_product_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers with an assigned manufacturer can update products.")
        return
    dialog = tk.Toplevel()
    dialog.title("Update Product")
    dialog.geometry("400x350")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Select Product:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    product_var = tk.StringVar()
    product_menu = tk.OptionMenu(dialog, product_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()])
    product_menu.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Product Number:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    product_number_entry = tk.Entry(dialog)
    product_number_entry.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Product Name:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5)
    product_name_entry = tk.Entry(dialog)
    product_name_entry.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Category ID:", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5)
    category_id_entry = tk.Entry(dialog)
    category_id_entry.grid(row=3, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Manufacturer ID:", bg=BG_COLOR).grid(row=4, column=0, padx=10, pady=5)
    manufacturer_id_entry = tk.Entry(dialog)
    manufacturer_id_entry.insert(0, str(CURRENT_USER['manufacturer_id']))  # prefill
    manufacturer_id_entry.grid(row=4, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Standard Batch Units:", bg=BG_COLOR).grid(row=5, column=0, padx=10, pady=5)
    batch_units_entry = tk.Entry(dialog)
    batch_units_entry.grid(row=5, column=1, padx=10, pady=5)

    def load_product():
        if product_var.get() == "Select":
            return
        product_id = product_var.get().split(" - ")[0]
        # Get current data
        sql = "SELECT product_number, product_name, category_id, manufacturer_id, standard_batch_units FROM PRODUCTS WHERE product_id = ?"
        rows, _ = queries._run_query(sql, params=(int(product_id),), columns=[])
        if rows and rows[0][0] != "No data":
            product_number_entry.delete(0, tk.END)
            product_number_entry.insert(0, rows[0][0])
            product_name_entry.delete(0, tk.END)
            product_name_entry.insert(0, rows[0][1])
            category_id_entry.delete(0, tk.END)
            category_id_entry.insert(0, rows[0][2])
            manufacturer_id_entry.delete(0, tk.END)
            manufacturer_id_entry.insert(0, rows[0][3])
            batch_units_entry.delete(0, tk.END)
            batch_units_entry.insert(0, rows[0][4])

    tk.Button(dialog, text="Load Product", bg=BTN_COLOR, fg="white", command=load_product).grid(row=6, column=0, pady=10)

    def submit():
        if product_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a product")
            return
        product_id = int(product_var.get().split(" - ")[0])
        result = queries.update_product(
            product_id,
            product_number_entry.get(),
            product_name_entry.get(),
            int(category_id_entry.get()),
            int(manufacturer_id_entry.get()),
            int(batch_units_entry.get())
        )
        tk.messagebox.showinfo("Result", result)
        dialog.destroy()
        show_table(frame, *queries.products_list())  # Refresh table

    tk.Button(dialog, text="Update Product", bg=BTN_COLOR, fg="white", command=submit).grid(row=6, column=1, pady=10)

def add_bom_ingredient_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers with an assigned manufacturer can add BOM ingredients.")
        return
    dialog = tk.Toplevel()
    dialog.title("Add BOM Ingredient")
    dialog.geometry("400x250")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Select Recipe Plan:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    plan_var = tk.StringVar()
    plan_menu = tk.OptionMenu(dialog, plan_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.recipe_plans_for_dropdown()])
    plan_menu.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Ingredient:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    ingredient_var = tk.StringVar()
    ingredient_menu = tk.OptionMenu(dialog, ingredient_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ingredient_menu.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Quantity Required (oz):", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5)
    qty_entry = tk.Entry(dialog)
    qty_entry.grid(row=2, column=1, padx=10, pady=5)

    def submit():
        if plan_var.get() == "Select" or ingredient_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select plan and ingredient")
            return
        plan_id = int(plan_var.get().split(" - ")[0])
        ingredient_id = int(ingredient_var.get().split(" - ")[0])
        qty = float(qty_entry.get())
        result = queries.insert_recipe_ingredient(plan_id, ingredient_id, qty)
        tk.messagebox.showinfo("Result", result)
        dialog.destroy()
        show_table(frame, *queries.product_bom_list())  # Refresh table

    tk.Button(dialog, text="Add Ingredient", bg=BTN_COLOR, fg="white", command=submit).grid(row=3, column=0, columnspan=2, pady=10)

def record_ingredient_receipt_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers with an assigned supplier can record ingredient receipts.")
        return
    dialog = tk.Toplevel()
    dialog.title("Record Ingredient Receipt")
    dialog.geometry("500x400")
    dialog.config(bg=BG_COLOR)

    fields = [
        ("Ingredient", "dropdown", queries.ingredients_for_dropdown()),
        ("Supplier", "dropdown", queries.suppliers_for_dropdown()),
        ("Batch ID", "entry"),
        ("Quantity Received (oz)", "entry"),
        ("Unit Cost per oz", "entry"),
        ("Formulation", "dropdown", queries.formulations_for_dropdown()),
        ("Received Date (YYYY-MM-DD)", "entry"),
        ("Expiration Date (YYYY-MM-DD)", "entry")
    ]

    entries = {}
    row = 0
    for label, typ, *args in fields:
        tk.Label(dialog, text=label + ":", bg=BG_COLOR).grid(row=row, column=0, padx=10, pady=5, sticky="e")
        if typ == "entry":
            entry = tk.Entry(dialog)
            entry.grid(row=row, column=1, padx=10, pady=5)
        elif typ == "dropdown":
            var = tk.StringVar()
            menu = tk.OptionMenu(dialog, var, *["Select"] + [f"{d[0]} - {d[1]}" for d in args[0]])
            if label == "Supplier":
                var.set(f"{CURRENT_USER['supplier_id']} - {queries.suppliers_for_dropdown()[CURRENT_USER['supplier_id']-1][1]}")  # prefill
            menu.grid(row=row, column=1, padx=10, pady=5)
            entry = var
        entries[label] = entry
        row += 1

    # Auto-generate Batch ID in format Bxxxx and make the field read-only
    try:
        if "Batch ID" in entries and isinstance(entries["Batch ID"], tk.Entry):
            _gen = generate_batch_id()
            entries["Batch ID"].insert(0, _gen)
            entries["Batch ID"].config(state='readonly')
    except Exception:
        pass

    def submit():
        try:
            ingredient_id = int(entries["Ingredient"].get().split(" - ")[0])
            supplier_id = int(entries["Supplier"].get().split(" - ")[0])
            batch_id = entries["Batch ID"].get()
            qty = float(entries["Quantity Received (oz)"].get())
            cost = float(entries["Unit Cost per oz"].get())
            formulation_id = int(entries["Formulation"].get().split(" - ")[0]) if entries["Formulation"].get() != "Select" else None
            received = entries["Received Date (YYYY-MM-DD)"].get()
            exp = entries["Expiration Date (YYYY-MM-DD)"].get()
            # Record receipt
            result = queries.record_ingredient_receipt(ingredient_id, supplier_id, batch_id, qty, cost, formulation_id, received, exp)
            tk.messagebox.showinfo("Result", result)
            dialog.destroy()
            show_table(frame, *queries.ingredient_batches_list())  # Refresh table
        except ValueError as e:
            tk.messagebox.showerror("Error", f"Invalid input: {e}")

    tk.Button(dialog, text="Record Receipt", bg=BTN_COLOR, fg="white", command=submit).grid(row=row, column=0, columnspan=2, pady=10)

def create_product_batch_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers with an assigned manufacturer can create product batches.")
        return
    dialog = tk.Toplevel()
    dialog.title("Create Product Batch")
    dialog.geometry("800x600")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Create Product Batch", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # Product selection
    product_frame = tk.Frame(dialog, bg=BG_COLOR)
    product_frame.pack(pady=5)
    tk.Label(product_frame, text="Select Product:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    product_var = tk.StringVar()
    product_menu = tk.OptionMenu(product_frame, product_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()])
    product_menu.grid(row=0, column=1, padx=10, pady=5)

    # Batch details
    details_frame = tk.Frame(dialog, bg=BG_COLOR)
    details_frame.pack(pady=5)
    tk.Label(details_frame, text="Batch ID:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    batch_id_entry = tk.Entry(details_frame, width=20)
    batch_id_entry.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(details_frame, text="Produced Units:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    units_entry = tk.Entry(details_frame, width=20)
    units_entry.grid(row=1, column=1, padx=10, pady=5)

    # Selection mode
    mode_frame = tk.Frame(dialog, bg=BG_COLOR)
    mode_frame.pack(pady=10)
    tk.Label(mode_frame, text="Lot Selection Mode:", bg=BG_COLOR).pack()
    selection_mode = tk.StringVar(value="fefo")
    tk.Radiobutton(mode_frame, text="Automatic FEFO (First Expired, First Out)", variable=selection_mode, value="fefo", bg=BG_COLOR).pack(anchor="w")
    tk.Radiobutton(mode_frame, text="Manual Lot Selection", variable=selection_mode, value="manual", bg=BG_COLOR).pack(anchor="w")

    # BOM display and manual selection area
    bom_frame = tk.Frame(dialog, bg=BG_COLOR)
    bom_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    bom_label = tk.Label(bom_frame, text="Bill of Materials (BOM):", bg=BG_COLOR, font=("Segoe UI", 12, "bold"))
    bom_label.pack(anchor="w")

    # Scrollable frame for BOM
    canvas = tk.Canvas(bom_frame, bg=BG_COLOR, height=200)
    scrollbar = tk.Scrollbar(bom_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg=BG_COLOR)

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    # Store manual selections
    manual_selections = {}

    def load_bom():
        # Clear previous BOM
        for widget in scrollable_frame.winfo_children():
            widget.destroy()

        if product_var.get() == "Select" or not units_entry.get():
            return

        try:
            product_id = int(product_var.get().split(" - ")[0])
            produced_units = int(units_entry.get())
        except ValueError:
            return

        # Get BOM
        bom_data, bom_columns = queries.get_product_bom_for_batch(product_id, produced_units)
        if not bom_data or bom_data[0][0] == "No BOM found":
            tk.Label(scrollable_frame, text="No active recipe plan found for this product", bg=BG_COLOR, fg="red").pack()
            return

        # Display BOM
        for i, (ing_id, ing_name, req_qty) in enumerate(bom_data):
            ing_frame = tk.Frame(scrollable_frame, bg=BG_COLOR, bd=1, relief="solid")
            ing_frame.pack(fill=tk.X, pady=2)

            tk.Label(ing_frame, text=f"{ing_name} (ID: {ing_id})", bg=BG_COLOR, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=5)
            tk.Label(ing_frame, text=f"Required: {req_qty} oz", bg=BG_COLOR).pack(anchor="w", padx=5)

            if selection_mode.get() == "manual":
                # Show available lots
                lots_data, lots_columns = queries.get_available_lots_for_ingredient(ing_id, CURRENT_USER['manufacturer_id'])
                if lots_data and lots_data[0][0] != "No lots available":
                    lots_frame = tk.Frame(ing_frame, bg=BG_COLOR)
                    lots_frame.pack(fill=tk.X, padx=5, pady=2)

                    tk.Label(lots_frame, text="Available Lots:", bg=BG_COLOR, font=("Segoe UI", 9, "bold")).pack(anchor="w")

                    # Lot selection
                    lot_vars = {}
                    for lot_row in lots_data:
                        lot_num, on_hand, exp_date, cost = lot_row
                        lot_frame = tk.Frame(lots_frame, bg=BG_COLOR)
                        lot_frame.pack(fill=tk.X)

                        var = tk.DoubleVar()
                        lot_vars[lot_num] = var

                        chk = tk.Checkbutton(lot_frame, text=f"Lot {lot_num}: {on_hand}oz (exp: {exp_date}) @ ${cost}/oz",
                                           variable=var, bg=BG_COLOR)
                        chk.pack(anchor="w")

                    manual_selections[ing_id] = {
                        'required_qty': float(req_qty),
                        'lots': lot_vars
                    }
                else:
                    tk.Label(ing_frame, text="No lots available!", bg=BG_COLOR, fg="red").pack(anchor="w", padx=5)

    def on_product_change(*args):
        load_bom()

    def on_units_change(*args):
        load_bom()

    def on_mode_change(*args):
        load_bom()

    product_var.trace("w", on_product_change)
    units_entry.bind("<KeyRelease>", on_units_change)
    selection_mode.trace("w", on_mode_change)

    def create_batch():
        if product_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a product")
            return
        if not batch_id_entry.get() or not units_entry.get():
            tk.messagebox.showerror("Error", "Please enter batch ID and produced units")
            return

        product_id = int(product_var.get().split(" - ")[0])
        batch_id = batch_id_entry.get()
        produced_units = int(units_entry.get())

        if selection_mode.get() == "fefo":
            # Use existing simple batch creation
            result = queries.create_product_batch(product_id, batch_id, produced_units, CURRENT_USER['manufacturer_id'])
        else:
            # Manual selection - build JSON consumptions
            consumptions = []
            total_required = {}
            total_allocated = {}

            # Get BOM first
            bom_data, _ = queries.get_product_bom_for_batch(product_id, produced_units)
            for ing_id, ing_name, req_qty in bom_data:
                total_required[ing_id] = float(req_qty)
                total_allocated[ing_id] = 0

            # Check manual selections
            for ing_id, selection in manual_selections.items():
                required = selection['required_qty']
                allocated = 0

                for lot_num, qty_var in selection['lots'].items():
                    qty = qty_var.get()
                    if qty > 0:
                        # Get lot details
                        lots_data, _ = queries.get_available_lots_for_ingredient(ing_id, CURRENT_USER['manufacturer_id'])
                        lot_info = next((lot for lot in lots_data if lot[0] == lot_num), None)
                        if lot_info and qty <= float(lot_info[1]):  # Check available quantity
                            consumptions.append({
                                "ingredient_batch_id": lot_num,
                                "quantity_consumed_oz": qty
                            })
                            allocated += qty
                        else:
                            tk.messagebox.showerror("Error", f"Invalid quantity for lot {lot_num}")
                            return

                if abs(allocated - required) > 0.01:  # Allow small floating point differences
                    tk.messagebox.showerror("Error", f"Incorrect quantity allocation for ingredient {ing_id}. Required: {required}oz, Allocated: {allocated}oz")
                    return

            if not consumptions:
                tk.messagebox.showerror("Error", "No lots selected for manual mode")
                return

            # Get active plan ID
            sql = "SELECT plan_id FROM RECIPE_PLANS WHERE product_id = ? AND is_active = TRUE"
            plan_rows, _ = queries._run_query(sql, params=(product_id,), columns=[])
            if not plan_rows or plan_rows[0][0] == "No data":
                tk.messagebox.showerror("Error", "No active recipe plan found")
                return
            plan_id = plan_rows[0][0]

            # Call stored procedure
            import datetime
            result = queries.sp_create_product_batch(
                product_id, CURRENT_USER['manufacturer_id'], plan_id, produced_units,
                batch_id, datetime.date.today().isoformat(), None,  # expiration date can be None
                json.dumps(consumptions), False  # manual selection
            )

        if isinstance(result, list) and len(result) > 0:
            tk.messagebox.showinfo("Success", f"Product batch created successfully")
            dialog.destroy()
            show_table(frame, *queries.product_batches_list())
        else:
            tk.messagebox.showerror("Error", f"Failed to create batch: {result}")

    tk.Button(dialog, text="Create Batch", bg=BTN_COLOR, fg="white", command=create_batch).pack(pady=20)

def declare_ingredient_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can declare ingredients.")
        return
    dialog = tk.Toplevel()
    dialog.title("Declare New Ingredient")
    dialog.geometry("500x500")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Declare New Ingredient", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    tk.Label(dialog, text="Ingredient Name:", bg=BG_COLOR).pack()
    name_entry = tk.Entry(dialog, width=40)
    name_entry.pack(pady=5)

    tk.Label(dialog, text="Type:", bg=BG_COLOR).pack()
    type_var = tk.StringVar(value="ATOMIC")
    tk.Radiobutton(dialog, text="Atomic", variable=type_var, value="ATOMIC", bg=BG_COLOR).pack()
    tk.Radiobutton(dialog, text="Compound", variable=type_var, value="COMPOUND", bg=BG_COLOR).pack()

    # Compound ingredients section
    compound_frame = tk.Frame(dialog, bg=BG_COLOR)
    compound_frame.pack(pady=10, fill=tk.BOTH, expand=True)

    tk.Label(compound_frame, text="Materials (for compound ingredients):", bg=BG_COLOR).pack(anchor="w")

    # Listbox for materials
    materials_listbox = tk.Listbox(compound_frame, height=6, width=60)
    materials_listbox.pack(pady=5)

    # Add material section
    add_frame = tk.Frame(compound_frame, bg=BG_COLOR)
    add_frame.pack(pady=5)

    tk.Label(add_frame, text="Select Material:", bg=BG_COLOR).grid(row=0, column=0, padx=5)
    material_var = tk.StringVar()
    material_menu = tk.OptionMenu(add_frame, material_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    material_menu.grid(row=0, column=1, padx=5)

    tk.Label(add_frame, text="Quantity (oz):", bg=BG_COLOR).grid(row=1, column=0, padx=5)
    qty_entry = tk.Entry(add_frame, width=10)
    qty_entry.grid(row=1, column=1, padx=5)

    def add_material():
        if material_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a material")
            return
        if not qty_entry.get():
            tk.messagebox.showerror("Error", "Please enter quantity")
            return
        material_id = int(material_var.get().split(" - ")[0])
        qty = float(qty_entry.get())
        material_name = material_var.get().split(" - ")[1]
        materials_listbox.insert(tk.END, f"{material_id} - {material_name}: {qty} oz")
        material_var.set("Select")
        qty_entry.delete(0, tk.END)

    def remove_material():
        selection = materials_listbox.curselection()
        if selection:
            materials_listbox.delete(selection[0])

    tk.Button(add_frame, text="Add Material", bg=BTN_COLOR, fg="white", command=add_material).grid(row=2, column=0, pady=5)
    tk.Button(add_frame, text="Remove Selected", bg=BTN_COLOR, fg="white", command=remove_material).grid(row=2, column=1, pady=5)

    # Initially hide compound frame
    def toggle_compound_frame():
        if type_var.get() == "COMPOUND":
            compound_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        else:
            compound_frame.pack_forget()

    type_var.trace("w", lambda *args: toggle_compound_frame())
    toggle_compound_frame()  # Initial state

    def submit():
        ingredient_name = name_entry.get().strip()
        if not ingredient_name:
            tk.messagebox.showerror("Error", "Please enter ingredient name")
            return

        ingredient_type = type_var.get()

        if ingredient_type == "COMPOUND":
            # Build JSON for materials
            materials = []
            for i in range(materials_listbox.size()):
                item = materials_listbox.get(i)
                material_id = int(item.split(" - ")[0])
                qty = float(item.split(": ")[1].replace(" oz", ""))
                materials.append({"child_ingredient_id": material_id, "quantity_oz": qty})

            if not materials:
                tk.messagebox.showerror("Error", "Compound ingredients must have at least one material")
                return

            # For now, create basic formulation - in real app would need more details
            result = queries.sp_supplier_define_ingredient(
                CURRENT_USER['supplier_id'], ingredient_name, ingredient_type,
                "1.0", 100.0, 10.0, None, None, True, json.dumps(materials)
            )
        else:
            # Atomic ingredient
            result = queries.insert_ingredient(ingredient_name, ingredient_type)

        if isinstance(result, list) and len(result) > 0:
            tk.messagebox.showinfo("Success", f"Ingredient '{ingredient_name}' declared successfully")
            dialog.destroy()
            show_table(frame, *queries.supplier_supplied_ingredients(CURRENT_USER['supplier_id']))
        else:
            tk.messagebox.showerror("Error", f"Failed to declare ingredient: {result}")

    tk.Button(dialog, text="Declare Ingredient", bg=BTN_COLOR, fg="white", command=submit).pack(pady=20)

def maintain_formulations_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can maintain formulations.")
        return
    dialog = tk.Toplevel()
    dialog.title("Add Formulation")
    dialog.geometry("400x300")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Select Supplier:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    supplier_var = tk.StringVar()
    supplier_menu = tk.OptionMenu(dialog, supplier_var, *["Select"] + [f"{s[0]} - {s[1]}" for s in queries.suppliers_for_dropdown()])
    supplier_var.set(f"{CURRENT_USER['supplier_id']} - {queries.suppliers_for_dropdown()[CURRENT_USER['supplier_id']-1][1]}")  # prefill
    supplier_menu.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Ingredient:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    ingredient_var = tk.StringVar()
    ingredient_menu = tk.OptionMenu(dialog, ingredient_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ingredient_menu.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Version No:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5)
    version_entry = tk.Entry(dialog)
    version_entry.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Pack Size (oz):", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5)
    pack_entry = tk.Entry(dialog)
    pack_entry.grid(row=3, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Price per Pack:", bg=BG_COLOR).grid(row=4, column=0, padx=10, pady=5)
    price_entry = tk.Entry(dialog)
    price_entry.grid(row=4, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Effective Date (YYYY-MM-DD):", bg=BG_COLOR).grid(row=5, column=0, padx=10, pady=5)
    date_entry = tk.Entry(dialog)
    date_entry.grid(row=5, column=1, padx=10, pady=5)

    def submit():
        if supplier_var.get() == "Select" or ingredient_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select supplier and ingredient")
            return
        supplier_id = int(supplier_var.get().split(" - ")[0])
        ingredient_id = int(ingredient_var.get().split(" - ")[0])
        version = int(version_entry.get())
        pack = float(pack_entry.get())
        price = float(price_entry.get())
        date = date_entry.get()
        result = queries.insert_supplier_formulation(supplier_id, ingredient_id, version, pack, price, date)
        tk.messagebox.showinfo("Result", result)
        dialog.destroy()
        show_table(frame, *queries.supplier_formulations_list())  # Refresh table

    tk.Button(dialog, text="Add Formulation", bg=BTN_COLOR, fg="white", command=submit).grid(row=6, column=0, columnspan=2, pady=10)

def viewer_product_batch_ingredient_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Viewer':
        messagebox.showerror("Access Denied", "Only viewers can generate this report.")
        return

    dialog = tk.Toplevel()
    dialog.title("Generate Ingredient List")
    dialog.geometry("520x280")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Ingredient List", font=("Segoe UI", 14, "bold"),
             bg=BG_COLOR, fg=HEADING_COLOR).grid(row=0, column=0, columnspan=3, pady=(10, 5))
    tk.Label(dialog, text="Follow: General → Product → Product_Batch → Ingredient List",
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#555555").grid(row=1, column=0, columnspan=3)

    tk.Label(dialog, text="Select Product:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5, sticky="e")
    product_var = tk.StringVar(value="Select")
    product_options = ["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()]
    product_menu = tk.OptionMenu(dialog, product_var, *product_options)
    product_menu.grid(row=2, column=1, padx=10, pady=5, sticky="w")

    tk.Label(dialog, text="Select Product Batch:", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5, sticky="e")
    batch_var = tk.StringVar(value="Select")
    batch_menu = tk.OptionMenu(dialog, batch_var, "Select")
    batch_menu.grid(row=3, column=1, padx=10, pady=5, sticky="w")

    batches_lookup = {}

    def refresh_batches(*_):
        batches_lookup.clear()
        batch_menu['menu'].delete(0, 'end')
        if product_var.get() == "Select":
            batch_var.set("Select")
            batch_menu['menu'].add_command(label="Select a product first", command=tk._setit(batch_var, "Select"))
            return
        try:
            product_id = int(product_var.get().split(" - ")[0])
        except (ValueError, IndexError):
            batch_var.set("Select")
            batch_menu['menu'].add_command(label="Invalid product", command=tk._setit(batch_var, "Select"))
            return
        batches = queries.product_batches_for_product(product_id)
        if not batches:
            batch_var.set("No batches found")
            batch_menu['menu'].add_command(label="No batches found", command=tk._setit(batch_var, "No batches found"))
            return
        batch_var.set("Select")
        for (batch_id, lot_number, production_date, plan_id, units, expiration_date) in batches:
            produced_on = production_date if production_date else "N/A"
            label = f"{lot_number} ({units} units on {produced_on})"
            batches_lookup[label] = lot_number
            batch_menu['menu'].add_command(label=label, command=tk._setit(batch_var, label))

    product_var.trace_add('write', refresh_batches)
    refresh_batches()

    def generate():
        selected = batch_var.get()
        if selected not in batches_lookup:
            messagebox.showerror("Missing Selection", "Please select a product batch")
            return
        lot_number = batches_lookup[selected]
        dialog.destroy()
        show_table(frame, *queries.flattened_ingredients_for_batch(lot_number))

    tk.Button(dialog, text="Generate", bg=BTN_COLOR, fg="white",
              command=generate).grid(row=4, column=0, columnspan=3, pady=15)

def compare_products_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Viewer':
        messagebox.showerror("Access Denied", "Only viewers can compare products.")
        return
    dialog = tk.Toplevel()
    dialog.title("Compare Products for DNC")
    dialog.geometry("500x300")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Select First Product:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    product1_var = tk.StringVar()
    product1_menu = tk.OptionMenu(dialog, product1_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()])
    product1_menu.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Plan for Product 1:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    plan1_var = tk.StringVar()
    plan1_menu = tk.OptionMenu(dialog, plan1_var, "Select")
    plan1_menu.grid(row=1, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Second Product:", bg=BG_COLOR).grid(row=2, column=0, padx=10, pady=5)
    product2_var = tk.StringVar()
    product2_menu = tk.OptionMenu(dialog, product2_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()])
    product2_menu.grid(row=2, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Plan for Product 2:", bg=BG_COLOR).grid(row=3, column=0, padx=10, pady=5)
    plan2_var = tk.StringVar()
    plan2_menu = tk.OptionMenu(dialog, plan2_var, "Select")
    plan2_menu.grid(row=3, column=1, padx=10, pady=5)

    def update_plan1():
        if product1_var.get() != "Select":
            product_id = int(product1_var.get().split(" - ")[0])
            plans = queries.get_recipe_plans_for_product(product_id)
            plan1_menu['menu'].delete(0, 'end')
            plan1_var.set("Select")
            for plan in plans:
                plan1_menu['menu'].add_command(label=f"{plan[0]} - v{plan[1]}", command=tk._setit(plan1_var, f"{plan[0]} - v{plan[1]}"))

    def update_plan2():
        if product2_var.get() != "Select":
            product_id = int(product2_var.get().split(" - ")[0])
            plans = queries.get_recipe_plans_for_product(product_id)
            plan2_menu['menu'].delete(0, 'end')
            plan2_var.set("Select")
            for plan in plans:
                plan2_menu['menu'].add_command(label=f"{plan[0]} - v{plan[1]}", command=tk._setit(plan2_var, f"{plan[0]} - v{plan[1]}"))

    tk.Button(dialog, text="Load Plans", bg=BTN_COLOR, fg="white", command=update_plan1).grid(row=1, column=2, padx=5)
    tk.Button(dialog, text="Load Plans", bg=BTN_COLOR, fg="white", command=update_plan2).grid(row=3, column=2, padx=5)

    def compare():
        if product1_var.get() == "Select" or product2_var.get() == "Select" or plan1_var.get() == "Select" or plan2_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select both products and their plans")
            return
        product_id_a = int(product1_var.get().split(" - ")[0])
        plan_id_a = int(plan1_var.get().split(" - ")[0])
        product_id_b = int(product2_var.get().split(" - ")[0])
        plan_id_b = int(plan2_var.get().split(" - ")[0])

        result = queries.compare_products_for_dnc(product_id_a, plan_id_a, product_id_b, plan_id_b)
        show_table(frame, *result)
        dialog.destroy()

    tk.Button(dialog, text="Compare", bg=BTN_COLOR, fg="white", command=compare).grid(row=4, column=0, columnspan=3, pady=10)

def recipe_plans_menu(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers can manage recipe plans.")
        return
    dialog = tk.Toplevel()
    dialog.title("Recipe Plans Management")
    dialog.geometry("600x400")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Recipe Plans Management", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # List existing plans
    plans_frame = tk.Frame(dialog, bg=BG_COLOR)
    plans_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    tk.Label(plans_frame, text="Existing Recipe Plans:", bg=BG_COLOR).pack(anchor="w")
    plans_listbox = tk.Listbox(plans_frame, height=8, width=80)
    plans_listbox.pack(pady=5)

    # Load plans for current manufacturer
    plans = queries.get_recipe_plans_for_manufacturer(CURRENT_USER['manufacturer_id'])
    for plan in plans:
        plans_listbox.insert(tk.END, f"Plan {plan[0]}: Product {plan[1]} - v{plan[2]} ({'Active' if plan[3] else 'Inactive'})")

    button_frame = tk.Frame(dialog, bg=BG_COLOR)
    button_frame.pack(pady=10)

    tk.Button(button_frame, text="Create New Plan", bg=BTN_COLOR, fg="white",
              command=lambda: create_recipe_plan_dialog(frame, dialog)).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Update Existing Plan", bg=BTN_COLOR, fg="white",
              command=lambda: update_recipe_plan_dialog(frame, dialog, plans_listbox)).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Set Active Plan", bg=BTN_COLOR, fg="white",
              command=lambda: set_active_plan_dialog(frame, dialog, plans_listbox)).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="View Plan Details", bg=BTN_COLOR, fg="white",
              command=lambda: view_plan_details_dialog(frame, dialog, plans_listbox)).pack(side=tk.LEFT, padx=5)

def batch_cost_summary_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers can view batch cost summaries.")
        return
    dialog = tk.Toplevel()
    dialog.title("Batch Cost Summary")
    dialog.geometry("400x200")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Enter Product Lot Number:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    lot_entry = tk.Entry(dialog, width=30)
    lot_entry.grid(row=0, column=1, padx=10, pady=5)

    def show_summary():
        lot_number = lot_entry.get().strip()
        if not lot_number:
            tk.messagebox.showerror("Error", "Please enter a lot number")
            return
        result = queries.batch_cost_summary(lot_number)
        show_table(frame, *result)
        dialog.destroy()

    tk.Button(dialog, text="Show Summary", bg=BTN_COLOR, fg="white", command=show_summary).grid(row=1, column=0, columnspan=2, pady=10)

def traceability_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers can perform traceability queries.")
        return
    dialog = tk.Toplevel()
    dialog.title("Recall & Traceability")
    dialog.geometry("500x300")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Traceability Query", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # Radio buttons for query type
    query_type = tk.StringVar(value="ingredient")

    tk.Radiobutton(dialog, text="By Ingredient ID", variable=query_type, value="ingredient", bg=BG_COLOR).pack(anchor="w", padx=20)
    ingredient_entry = tk.Entry(dialog, width=30)
    ingredient_entry.pack(pady=5)

    tk.Radiobutton(dialog, text="By Lot Number", variable=query_type, value="lot", bg=BG_COLOR).pack(anchor="w", padx=20)
    lot_entry = tk.Entry(dialog, width=30)
    lot_entry.pack(pady=5)

    # Date range
    date_frame = tk.Frame(dialog, bg=BG_COLOR)
    date_frame
    tk.Label(date_frame, text="Date Range (optional):", bg=BG_COLOR).grid(row=0, column=0, columnspan=2, pady=5)
    tk.Label(date_frame, text="From (YYYY-MM-DD):", bg=BG_COLOR).grid(row=1, column=0, padx=5)
    from_date = tk.Entry(date_frame, width=15)
    from_date.grid(row=1, column=1, padx=5)
    tk.Label(date_frame, text="To (YYYY-MM-DD):", bg=BG_COLOR).grid(row=2, column=0, padx=5)
    to_date = tk.Entry(date_frame, width=15)
    to_date.grid(row=2, column=1, padx=5)

    def search():
        if query_type.get() == "ingredient":
            ingredient_id = ingredient_entry.get().strip()
            if not ingredient_id:
                tk.messagebox.showerror("Error", "Please enter an ingredient ID")
                return
            try:
                ing_id = int(ingredient_id)
                result = queries.traceability(ing_id, None, from_date.get(), to_date.get())
            except ValueError:
                tk.messagebox.showerror("Error", "Ingredient ID must be a number")
                return
        else:
            lot_number = lot_entry.get().strip()
            if not lot_number:
                tk.messagebox.showerror("Error", "Please enter a lot number")
                return
            result = queries.traceability(None, lot_number, from_date.get(), to_date.get())

        show_table(frame, *result)
        dialog.destroy()

    tk.Button(dialog, text="Search", bg=BTN_COLOR, fg="white", command=search).pack(pady=10)

def manage_ingredients_supplied_dialog(frame):
    """Dialog to add/remove ingredients that this supplier can provide"""
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can manage their supplied ingredients.")
        return
    
    dialog = tk.Toplevel()
    dialog.title("Manage Ingredients Supplied")
    dialog.geometry("700x500")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Manage Ingredients Supplied", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)
    tk.Label(dialog, text=f"Supplier ID: {CURRENT_USER['supplier_id']}", font=("Segoe UI", 10), bg=BG_COLOR).pack()

    # Current supplied ingredients
    current_frame = tk.Frame(dialog, bg=BG_COLOR)
    current_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    tk.Label(current_frame, text="Currently Supplied Ingredients:", bg=BG_COLOR, font=("Segoe UI", 11, "bold")).pack(anchor="w")
    
    current_listbox = tk.Listbox(current_frame, height=10, width=80)
    current_listbox.pack(pady=5, fill=tk.BOTH, expand=True)

    scrollbar = tk.Scrollbar(current_frame, orient="vertical", command=current_listbox.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    current_listbox.config(yscrollcommand=scrollbar.set)

    def refresh_list():
        current_listbox.delete(0, tk.END)
        rows, _ = queries.supplier_supplied_ingredients(CURRENT_USER['supplier_id'])
        for row in rows:
            if row[0] != "No ingredients supplied":
                current_listbox.insert(tk.END, f"ID: {row[1]} - {row[2]} ({row[3]})")

    refresh_list()

    # Per requirements: no add/edit functionality here, only display.
    tk.Label(dialog, text="(This view is read-only. Use 'Ingredients' section to add or update.)",
             bg=BG_COLOR, fg="#666666", font=("Segoe UI", 9, "italic")).pack(pady=5)

def add_new_ingredient_dialog(frame):
    """Dialog to add a new ingredient (atomic or compound)"""
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can add ingredients.")
        return
    
    dialog = tk.Toplevel()
    dialog.title("Add New Ingredient")
    dialog.geometry("800x600")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Add New Ingredient", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # Ingredient Name
    name_frame = tk.Frame(dialog, bg=BG_COLOR)
    name_frame.pack(pady=5)
    tk.Label(name_frame, text="Ingredient Name:", bg=BG_COLOR, width=15, anchor="e").pack(side=tk.LEFT, padx=5)
    name_entry = tk.Entry(name_frame, width=30)
    name_entry.pack(side=tk.LEFT, padx=5)

    # Type selection
    type_frame = tk.Frame(dialog, bg=BG_COLOR)
    type_frame.pack(pady=5)
    tk.Label(type_frame, text="Type:", bg=BG_COLOR, width=15, anchor="e").pack(side=tk.LEFT, padx=5)
    type_var = tk.StringVar(value="ATOMIC")
    tk.Radiobutton(type_frame, text="Atomic", variable=type_var, value="ATOMIC", bg=BG_COLOR).pack(side=tk.LEFT, padx=5)
    tk.Radiobutton(type_frame, text="Compound", variable=type_var, value="COMPOUND", bg=BG_COLOR).pack(side=tk.LEFT, padx=5)

    # Compound ingredients section
    compound_frame = tk.Frame(dialog, bg=BG_COLOR, bd=1, relief="groove")
    compound_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    tk.Label(compound_frame, text="Compound Ingredients (one-level children):", bg=BG_COLOR, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=5, pady=5)
    tk.Label(compound_frame, text="(Only for compound ingredients - leave empty for atomic)", bg=BG_COLOR, font=("Segoe UI", 8, "italic"), fg="#666666").pack(anchor="w", padx=5)

    materials_list = tk.Listbox(compound_frame, height=6, width=70)
    materials_list.pack(pady=5, padx=10)

    materials_data = []  # [(ingredient_id, ingredient_name, quantity)]

    add_material_frame = tk.Frame(compound_frame, bg=BG_COLOR)
    add_material_frame.pack(pady=5)

    tk.Label(add_material_frame, text="Material:", bg=BG_COLOR).grid(row=0, column=0, padx=5)
    material_var = tk.StringVar()
    material_menu = tk.OptionMenu(add_material_frame, material_var, "Select", *[f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    material_menu.grid(row=0, column=1, padx=5)

    tk.Label(add_material_frame, text="Quantity (oz):", bg=BG_COLOR).grid(row=1, column=0, padx=5)
    qty_entry = tk.Entry(add_material_frame, width=10)
    qty_entry.grid(row=1, column=1, padx=5)

    def add_material():
        if material_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a material")
            return
        if not qty_entry.get():
            tk.messagebox.showerror("Error", "Please enter quantity")
            return
        material_id = int(material_var.get().split(" - ")[0])
        qty = float(qty_entry.get())
        material_name = material_var.get().split(" - ")[1]
        materials_list.insert(tk.END, f"{material_id} - {material_name}: {qty} oz")
        # keep parallel data structure for saving
        materials_data.append((material_id, material_name, qty))
        material_var.set("Select")
        qty_entry.delete(0, tk.END)

    def remove_material():
        selection = materials_list.curselection()
        if selection:
            materials_list.delete(selection[0])

    tk.Button(add_material_frame, text="Add Material", bg=BTN_COLOR, fg="white", command=add_material).grid(row=2, column=0, pady=5)
    tk.Button(add_material_frame, text="Remove Selected", bg=BTN_COLOR, fg="white", command=remove_material).grid(row=2, column=1, pady=5)

    # Pricing section
    pricing_frame = tk.Frame(dialog, bg=BG_COLOR, bd=1, relief="groove")
    pricing_frame.pack(fill=tk.X, padx=20, pady=10)

    tk.Label(pricing_frame, text="Pricing & Version Information:", bg=BG_COLOR, font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=5, pady=5)

    price_form = tk.Frame(pricing_frame, bg=BG_COLOR)
    price_form.pack(padx=10, pady=5)

    tk.Label(price_form, text="Version:", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=3)
    version_entry = tk.Entry(price_form, width=12)
    version_entry.insert(0, "1")
    version_entry.grid(row=0, column=1, padx=5, pady=3)

    tk.Label(price_form, text="Pack Size (oz):", bg=BG_COLOR).grid(row=0, column=2, sticky="e", padx=5, pady=3)
    pack_size_entry = tk.Entry(price_form, width=12)
    pack_size_entry.grid(row=0, column=3, padx=5, pady=3)

    tk.Label(price_form, text="Price per Pack:", bg=BG_COLOR).grid(row=1, column=0, sticky="e", padx=5, pady=3)
    price_entry = tk.Entry(price_form, width=12)
    price_entry.grid(row=1, column=1, padx=5, pady=3)

    # Effective date section
    date_frame = tk.Frame(pricing_frame, bg=BG_COLOR)
    date_frame.pack(padx=10, pady=5)

    tk.Label(date_frame, text="Effective Start (YYYY-MM-DD):", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=3)
    start_date_entry = tk.Entry(date_frame, width=15)
    start_date_entry.insert(0, "2025-01-01")
    start_date_entry.grid(row=0, column=1, padx=5, pady=3)

    tk.Label(date_frame, text="Effective End (YYYY-MM-DD):", bg=BG_COLOR).grid(row=1, column=0, sticky="e", padx=5, pady=3)
    end_date_entry = tk.Entry(date_frame, width=15)
    end_date_entry.insert(0, "2025-12-31")
    end_date_entry.grid(row=1, column=1, padx=5, pady=3)

    def save_ingredient():
        name = name_entry.get().strip()
        ing_type = type_var.get()
        
        if not name:
            messagebox.showerror("Error", "Ingredient name is required")
            return

        try:
            # Read all inputs
            version = int(version_entry.get()) if version_entry.get().strip() else 1
            pack_size = float(pack_size_entry.get())
            price = float(price_entry.get())
            start_date = start_date_entry.get().strip()
            end_date = end_date_entry.get().strip()

            if pack_size <= 0 or price < 0:
                messagebox.showerror("Error", "Pack size must be > 0 and price >= 0")
                return
            
            if not start_date or not end_date:
                messagebox.showerror("Error", "Effective start and end dates are required")
                return

            # Build children JSON for compound ingredients
            children_json = None
            if ing_type == "COMPOUND":
                if not materials_data:
                    messagebox.showerror("Error", "Compound ingredient must have at least one material")
                    return
                children = []
                for mat_id, mat_name, qty in materials_data:
                    children.append({"child_ingredient_id": mat_id, "quantity_oz": qty})
                children_json = json.dumps(children)

            # Create ingredient first
            ingredient_result = queries.create_ingredient(name, ing_type)
            print(f"DEBUG: create_ingredient returned: {ingredient_result}")
            if "Error" in str(ingredient_result):
                messagebox.showerror("Error", f"Failed to create ingredient: {ingredient_result}")
                return
            
            ingredient_id = ingredient_result
            print(f"DEBUG: Ingredient ID: {ingredient_id}")
            
            # Add composition for compound ingredients
            if ing_type == "COMPOUND":
                for mat_id, mat_name, qty in materials_data:
                    queries.add_ingredient_composition(ingredient_id, mat_id, qty)
            
            # Add supplier formulation (this makes it visible in manage ingredients)
            print(f"DEBUG: Calling add_supplier_formulation with supplier_id={CURRENT_USER['supplier_id']}, ingredient_id={ingredient_id}, version={version}")
            form_result = queries.add_supplier_formulation(
                CURRENT_USER['supplier_id'], ingredient_id, version, 
                pack_size, price, start_date, end_date
            )
            print(f"DEBUG: add_supplier_formulation returned: {form_result}")
            
            if form_result == "OK":
                # If compound, add formulation materials
                if ing_type == "COMPOUND":
                    for mat_id, mat_name, qty in materials_data:
                        queries.add_supplier_formulation_materials(
                            CURRENT_USER['supplier_id'], ingredient_id, mat_id, qty
                        )
                
                messagebox.showinfo("Success", f"Ingredient '{name}' created successfully with ID {ingredient_id}")
                dialog.destroy()
                # Open manage dialog to show the new ingredient
                try:
                    manage_ingredients_supplied_dialog(frame)
                except Exception:
                    pass
            else:
                messagebox.showerror("Error", f"Ingredient created but formulation failed: {form_result}")
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")

    tk.Button(dialog, text="Save Ingredient", bg=BTN_COLOR, fg="white", font=("Segoe UI", 11, "bold"), command=save_ingredient).pack(pady=10)

def update_ingredient_dialog(frame):
    """Dialog to update an existing ingredient (name, price, pack size, quantity) and manage compounds"""
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can update ingredients.")
        return
    
    dialog = tk.Toplevel()
    dialog.title("Update Ingredient")
    dialog.geometry("700x650")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Update Ingredient", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)
    tk.Label(dialog, text="Select an ingredient supplied by your company to update its details", 
             font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#666666").pack(pady=5)

    # Get ingredients supplied by this supplier ONLY
    rows, _ = queries.supplier_supplied_ingredients(CURRENT_USER['supplier_id'])
    ingredient_options = []
    ingredient_map = {}  # Map display string to (ing_id, ing_name, ing_type)
    
    if rows and rows[0][0] != "No ingredients supplied":
        for row in rows:
            ing_id = row[1]
            ing_name = row[2]
            ing_type = row[3]
            display = f"{ing_id} - {ing_name} ({ing_type})"
            ingredient_options.append(display)
            ingredient_map[display] = (ing_id, ing_name, ing_type)
    
    if not ingredient_options:
        tk.Label(dialog, text="No ingredients supplied by your company", 
                 bg=BG_COLOR, fg="red", font=("Segoe UI", 11)).pack(pady=20)
        tk.Button(dialog, text="Close", bg="#999999", fg="white", command=dialog.destroy).pack(pady=10)
        return
    
    selection_frame = tk.Frame(dialog, bg=BG_COLOR)
    selection_frame.pack(pady=10)

    tk.Label(selection_frame, text="Select Ingredient:", bg=BG_COLOR).pack()
    ingredient_var = tk.StringVar(value="Select")
    ingredient_menu = tk.OptionMenu(selection_frame, ingredient_var, "Select", *ingredient_options)
    ingredient_menu.pack(pady=5)

    # Main content frame with tabs-like structure
    content_frame = tk.Frame(dialog, bg=BG_COLOR, bd=1, relief="groove")
    content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    # Pricing Section
    pricing_frame = tk.LabelFrame(content_frame, text="Pricing Information", bg=BG_COLOR, 
                                  font=("Segoe UI", 10, "bold"), fg=HEADING_COLOR)
    pricing_frame.pack(fill=tk.X, padx=10, pady=10)

    price_form = tk.Frame(pricing_frame, bg=BG_COLOR)
    price_form.pack(padx=10, pady=10)

    tk.Label(price_form, text="Version No:", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=3)
    version_entry = tk.Entry(price_form, width=8)
    version_entry.grid(row=0, column=1, padx=5, pady=3)

    tk.Label(price_form, text="Pack Size (oz):", bg=BG_COLOR).grid(row=0, column=2, sticky="e", padx=5, pady=3)
    pack_size_entry = tk.Entry(price_form, width=12)
    pack_size_entry.grid(row=0, column=3, padx=5, pady=3)

    tk.Label(price_form, text="Price per Pack:", bg=BG_COLOR).grid(row=1, column=0, sticky="e", padx=5, pady=3)
    price_entry = tk.Entry(price_form, width=12)
    price_entry.grid(row=1, column=1, padx=5, pady=3)

    tk.Label(price_form, text="Start Date (YYYY-MM-DD):", bg=BG_COLOR).grid(row=1, column=2, sticky="e", padx=5, pady=3)
    start_date_entry = tk.Entry(price_form, width=12)
    start_date_entry.grid(row=1, column=3, padx=5, pady=3)

    tk.Label(price_form, text="End Date (YYYY-MM-DD):", bg=BG_COLOR).grid(row=2, column=0, sticky="e", padx=5, pady=3)
    end_date_entry = tk.Entry(price_form, width=12)
    end_date_entry.grid(row=2, column=1, padx=5, pady=3)

    # Ingredient Name Update
    name_frame = tk.LabelFrame(content_frame, text="Ingredient Details", bg=BG_COLOR,
                               font=("Segoe UI", 10, "bold"), fg=HEADING_COLOR)
    name_frame.pack(fill=tk.X, padx=10, pady=10)


    name_inner = tk.Frame(name_frame, bg=BG_COLOR)
    name_inner.pack(padx=10, pady=10)

    tk.Label(name_inner, text="Ingredient Name:", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=5)
    name_entry = tk.Entry(name_inner, width=30)
    name_entry.grid(row=0, column=1, padx=5, pady=5)

    # Quantity fields
    qty_frame = tk.LabelFrame(content_frame, text="Quantity Information", bg=BG_COLOR,
                              font=("Segoe UI", 10, "bold"), fg=HEADING_COLOR)
    qty_frame.pack(fill=tk.X, padx=10, pady=10)

    qty_inner = tk.Frame(qty_frame, bg=BG_COLOR)
    qty_inner.pack(padx=10, pady=10)

    tk.Label(qty_inner, text="Quantity (oz):", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=5)
    qty_entry = tk.Entry(qty_inner, width=20)
    qty_entry.grid(row=0, column=1, padx=5, pady=5)

    # Compound Ingredients Section (hidden by default)
    compound_frame = tk.LabelFrame(content_frame, text="Compound Ingredients (for compound type)", 
                                   bg=BG_COLOR, font=("Segoe UI", 10, "bold"), fg=HEADING_COLOR)
    compound_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    tk.Label(compound_frame, text="Constituent ingredients (one-level children):",
             bg=BG_COLOR, font=("Segoe UI", 9)).pack(anchor="w", padx=5, pady=5)

    materials_list = tk.Listbox(compound_frame, height=6, width=70)
    materials_list.pack(pady=5, padx=10)

    materials_data = []

    add_material_frame = tk.Frame(compound_frame, bg=BG_COLOR)
    add_material_frame.pack(pady=5)

    tk.Label(add_material_frame, text="Material:", bg=BG_COLOR).grid(row=0, column=0, padx=5)
    material_var = tk.StringVar()
    material_menu = tk.OptionMenu(add_material_frame, material_var, "Select")
    material_menu.grid(row=0, column=1, padx=5)

    tk.Label(add_material_frame, text="Quantity (oz):", bg=BG_COLOR).grid(row=1, column=0, padx=5)
    mat_qty_entry = tk.Entry(add_material_frame, width=10)
    mat_qty_entry.grid(row=1, column=1, padx=5)

    def refresh_material_menu():
        """Refresh material menu to show all ingredients except currently selected"""
        material_menu['menu'].delete(0, 'end')
        material_menu['menu'].add_command(label="Select", command=tk._setit(material_var, "Select"))
        all_ings = queries.ingredients_for_dropdown()
        if all_ings:
            for ing in all_ings:
                if ing[0] != "No data":
                    label = f"{ing[0]} - {ing[1]}"
                    material_menu['menu'].add_command(label=label, command=tk._setit(material_var, label))

    refresh_material_menu()

    def add_material():
        if material_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a material")
            return
        try:
            mat_id = int(material_var.get().split(" - ")[0])
            mat_name = material_var.get().split(" - ")[1]
            qty = float(mat_qty_entry.get())
            if qty <= 0:
                tk.messagebox.showerror("Error", "Quantity must be > 0")
                return
            materials_data.append((mat_id, mat_name, qty))
            materials_list.insert(tk.END, f"{mat_name}: {qty} oz")
            material_var.set("Select")
            mat_qty_entry.delete(0, tk.END)
        except ValueError:
            tk.messagebox.showerror("Error", "Invalid quantity")

    tk.Button(add_material_frame, text="Add Material", bg=BTN_COLOR, fg="white", command=add_material).grid(row=2, column=0, pady=5)

    def remove_material():
        selection = materials_list.curselection()
        if selection:
            idx = selection[0]
            materials_list.delete(idx)
            materials_data.pop(idx)

    tk.Button(compound_frame, text="Remove Selected Material", bg="#D9534F", fg="white", command=remove_material).pack(pady=5)

    def load_ingredient():
        """Load ingredient data when selected"""
        if ingredient_var.get() == "Select" or ingredient_var.get() not in ingredient_map:
            return
        
        ing_id, ing_name, ing_type = ingredient_map[ingredient_var.get()]
        
        # Load ingredient name
        name_entry.delete(0, tk.END)
        name_entry.insert(0, ing_name)
        
        # Clear and load compound materials if compound type
        materials_data.clear()
        materials_list.delete(0, tk.END)
        
        if ing_type == "COMPOUND":
            compound_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            # Load existing composition
            sql = """
            SELECT ci.ingredient_id, ci.ingredient_name, ic.quantity_required_oz
            FROM INGREDIENT_COMPOSITION ic
            JOIN INGREDIENTS ci ON ic.child_ingredient_id = ci.ingredient_id
            WHERE ic.parent_ingredient_id = ?
            ORDER BY ci.ingredient_name
            """
            rows, _ = queries._run_query(sql, params=(ing_id,), columns=[])
            if rows and rows[0][0] != "No data":
                for row in rows:
                    child_id, child_name, qty = row
                    materials_data.append((child_id, child_name, qty))
                    materials_list.insert(tk.END, f"{child_name}: {qty} oz")
        else:
            compound_frame.pack_forget()
        
        # Load formulation data from supplier formulations
        sql = """
        SELECT version_no, pack_size_oz, price_per_pack, effective_start, effective_end
        FROM SUPPLIER_FORMULATIONS
        WHERE supplier_id = ? AND ingredient_id = ?
        ORDER BY version_no DESC
        LIMIT 1
        """
        form_rows, _ = queries._run_query(sql, params=(CURRENT_USER['supplier_id'], ing_id), columns=[])
        if form_rows and form_rows[0][0] != "No data":
            version_entry.delete(0, tk.END)
            version_entry.insert(0, str(form_rows[0][0]))
            pack_size_entry.delete(0, tk.END)
            pack_size_entry.insert(0, str(form_rows[0][1]))
            price_entry.delete(0, tk.END)
            price_entry.insert(0, str(form_rows[0][2]))
            start_date_entry.delete(0, tk.END)
            start_date_entry.insert(0, str(form_rows[0][3]) if form_rows[0][3] else "2025-01-01")
            end_date_entry.delete(0, tk.END)
            end_date_entry.insert(0, str(form_rows[0][4]) if form_rows[0][4] else "2025-12-31")

    ingredient_var.trace("w", lambda *args: load_ingredient())

    def save_changes():
        if ingredient_var.get() == "Select" or ingredient_var.get() not in ingredient_map:
            messagebox.showerror("Error", "Please select an ingredient")
            return
        
        ing_id, old_ing_name, ing_type = ingredient_map[ingredient_var.get()]
        
        try:
            # Update ingredient name if changed
            new_ing_name = name_entry.get().strip()
            if new_ing_name and new_ing_name != old_ing_name:
                result = queries.update_ingredient(ing_id, new_ing_name, ing_type)
                if "Error" in result:
                    messagebox.showerror("Error", f"Failed to update ingredient name: {result}")
                    return

            # Update pricing formulation
            pack_size = float(pack_size_entry.get())
            price = float(price_entry.get())
            start_date = start_date_entry.get().strip()
            end_date = end_date_entry.get().strip()

            if pack_size <= 0 or price < 0:
                messagebox.showerror("Error", "Pack size must be > 0 and price >= 0")
                return

            # Compute next version number automatically from DB
            try:
                conn = queries.connect_to_db()
                if not conn:
                    messagebox.showerror("Error", "Failed to connect to DB to determine next version")
                    return
                cur = conn.cursor()
                cur.execute("SELECT MAX(version_no) FROM SUPPLIER_FORMULATIONS WHERE supplier_id = ? AND ingredient_id = ?", (CURRENT_USER['supplier_id'], ing_id))
                row = cur.fetchone()
                conn.close()
                max_version = row[0] if row and row[0] is not None else 0
                new_version = int(max_version) + 1
            except Exception as e:
                try:
                    conn.close()
                except Exception:
                    pass
                messagebox.showerror("Error", f"Failed to compute next version: {e}")
                return

            # Insert new formulation record using next version
            result = queries.add_supplier_formulation(CURRENT_USER['supplier_id'], ing_id, new_version, pack_size, price, start_date, end_date)
            if result != "OK":
                messagebox.showerror("Error", f"Failed to update formulation: {result}")
                return

            # Update compound ingredients if applicable
            if ing_type == "COMPOUND":
                # Clear existing composition
                conn = queries.connect_to_db()
                if conn:
                    try:
                        cur = conn.cursor()
                        cur.execute("DELETE FROM INGREDIENT_COMPOSITION WHERE parent_ingredient_id = ?", (ing_id,))
                        
                        # Add new materials
                        for mat_id, mat_name, qty in materials_data:
                            cur.execute("INSERT INTO INGREDIENT_COMPOSITION (parent_ingredient_id, child_ingredient_id, quantity_required_oz) VALUES (?, ?, ?)",
                                      (ing_id, mat_id, qty))
                        
                        conn.commit()
                        conn.close()
                    except Exception as e:
                        conn.close()
                        messagebox.showerror("Error", f"Failed to update materials: {str(e)}")
                        return

            messagebox.showinfo("Success", "Ingredient updated successfully")
            dialog.destroy()
            # Refresh table
            show_table(frame, *queries.supplier_supplied_ingredients(CURRENT_USER['supplier_id']))
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")

    tk.Button(dialog, text="Save Changes", bg=BTN_COLOR, fg="white", font=("Segoe UI", 11, "bold"), command=save_changes).pack(pady=15)

def create_ingredient_batch_dialog(frame):
    """Dialog to create a new ingredient batch with lot number <ingredientId>-<supplierId>-<batchId>"""
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can create ingredient batches.")
        return
    
    dialog = tk.Toplevel()
    dialog.title("Receive Ingredient Batch")
    dialog.geometry("500x450")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Receive Ingredient Batch", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)
    tk.Label(dialog, text=f"Supplier ID: {CURRENT_USER['supplier_id']}", font=("Segoe UI", 10), bg=BG_COLOR).pack()
    tk.Label(dialog, text="Lot format: <ingredientId>-<supplierId>-<batchId>", font=("Segoe UI", 9, "italic"), bg=BG_COLOR, fg="#666666").pack(pady=5)
    tk.Label(dialog, text="(Only displaying ingredients this supplier supplies)", font=("Segoe UI", 8, "italic"), bg=BG_COLOR, fg="#999999").pack(pady=2)

    form_frame = tk.Frame(dialog, bg=BG_COLOR)
    form_frame.pack(pady=10)

    tk.Label(form_frame, text="Ingredient:", bg=BG_COLOR).grid(row=0, column=0, sticky="e", padx=5, pady=5)
    ingredient_var = tk.StringVar(value="Select")
    
    # Get ingredients supplied by this supplier ONLY
    rows, _ = queries.supplier_supplied_ingredients(CURRENT_USER['supplier_id'])
    ingredient_options = []
    if rows and rows[0][0] != "No ingredients supplied":
        ingredient_options = [f"{row[1]} - {row[2]}" for row in rows]
    
    if not ingredient_options:
        tk.Label(form_frame, text="No ingredients supplied", bg=BG_COLOR, fg="red").grid(row=0, column=1, padx=5, pady=5)
        tk.Button(dialog, text="Close", bg="#999999", fg="white", command=dialog.destroy).pack(pady=10)
        return
    
    ingredient_menu = tk.OptionMenu(form_frame, ingredient_var, "Select", *ingredient_options)
    ingredient_menu.grid(row=0, column=1, padx=5, pady=5)

    tk.Label(form_frame, text="Batch ID:", bg=BG_COLOR).grid(row=1, column=0, sticky="e", padx=5, pady=5)
    batch_id_entry = tk.Entry(form_frame, width=20)
    # Auto-generate a batch id (timestamp-based) and make it read-only
    # Auto-generate a batch id in format Bxxxx and make it read-only
    _auto_batch_id = generate_batch_id()
    batch_id_entry.insert(0, _auto_batch_id)
    batch_id_entry.config(state='readonly')
    batch_id_entry.grid(row=1, column=1, padx=5, pady=5)

    tk.Label(form_frame, text="Quantity (oz):", bg=BG_COLOR).grid(row=2, column=0, sticky="e", padx=5, pady=5)
    qty_entry = tk.Entry(form_frame, width=15)
    qty_entry.grid(row=2, column=1, padx=5, pady=5)

    tk.Label(form_frame, text="Cost:", bg=BG_COLOR).grid(row=3, column=0, sticky="e", padx=5, pady=5)
    cost_entry = tk.Entry(form_frame, width=15)
    cost_entry.grid(row=3, column=1, padx=5, pady=5)

    tk.Label(form_frame, text="Intake Date:", bg=BG_COLOR).grid(row=4, column=0, sticky="e", padx=5, pady=5)
    intake_date_entry = tk.Entry(form_frame, width=15)
    intake_date_entry.insert(0, "2025-11-14")
    intake_date_entry.grid(row=4, column=1, padx=5, pady=5)

    tk.Label(form_frame, text="Expiration Date:", bg=BG_COLOR).grid(row=5, column=0, sticky="e", padx=5, pady=5)
    exp_date_entry = tk.Entry(form_frame, width=15)
    exp_date_entry.insert(0, "2026-02-12")  # 90 days from 2025-11-14
    exp_date_entry.grid(row=5, column=1, padx=5, pady=5)

    tk.Label(dialog, text="Note: Expiration must be >= Intake + 90 days", font=("Segoe UI", 8, "italic"), bg=BG_COLOR, fg="#D9534F").pack()

    lot_preview_label = tk.Label(dialog, text="Lot Number: ", font=("Segoe UI", 10, "bold"), bg=BG_COLOR)
    lot_preview_label.pack(pady=10)

    def update_lot_preview(*args):
        if ingredient_var.get() != "Select" and batch_id_entry.get():
            ing_id = ingredient_var.get().split(" - ")[0]
            batch_id = batch_id_entry.get().strip()
            lot_number = f"{ing_id}-{CURRENT_USER['supplier_id']}-{batch_id}"
            lot_preview_label.config(text=f"Lot Number: {lot_number}")
        else:
            lot_preview_label.config(text="Lot Number: ")

    ingredient_var.trace("w", update_lot_preview)
    # batch id is generated and read-only; still update preview when other fields change
    batch_id_entry.bind("<KeyRelease>", update_lot_preview)

    def create_batch():
        if ingredient_var.get() == "Select":
            messagebox.showerror("Error", "Please select an ingredient")
            return
        
        try:
            ingredient_id = int(ingredient_var.get().split(" - ")[0])
            # read-only entry contains auto-generated batch id
            batch_id = batch_id_entry.get().strip()
            quantity = float(qty_entry.get())
            cost = float(cost_entry.get())
            intake_date = intake_date_entry.get().strip()
            exp_date = exp_date_entry.get().strip()

            if not batch_id:
                messagebox.showerror("Error", "Batch ID is required")
                return
            
            if quantity <= 0 or cost < 0:
                messagebox.showerror("Error", "Quantity must be > 0 and cost >= 0")
                return

            # Compute lot number
            lot_number = f"{ingredient_id}-{CURRENT_USER['supplier_id']}-{batch_id}"

            # Create batch. Pass the short batch id (Bxxxx) as the first arg
            result = queries.create_ingredient_batch(
                batch_id, ingredient_id, CURRENT_USER['supplier_id'],
                quantity, cost, intake_date, exp_date
            )

            # create_ingredient_batch returns an informational string on success
            # Treat messages starting with Error/Rejected or containing 'failed' as failures
            if isinstance(result, str) and (result.lower().startswith('error') or result.lower().startswith('rejected') or 'failed' in result.lower()):
                messagebox.showerror("Error", f"Failed to create batch: {result}")
            else:
                messagebox.showinfo("Success", f"Ingredient batch created successfully\nLot Number: {lot_number}")
                dialog.destroy()
        except ValueError as e:
            messagebox.showerror("Error", f"Invalid input: {e}")
        except Exception as e:
            messagebox.showerror("Error", f"Error: {e}")

    tk.Button(dialog, text="Create Batch", bg=BTN_COLOR, fg="white", font=("Segoe UI", 11, "bold"), command=create_batch).pack(pady=10)

def dnc_management_dialog(frame):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Supplier' or CURRENT_USER['supplier_id'] is None:
        messagebox.showerror("Access Denied", "Only suppliers can manage DNC lists.")
        return
    dialog = tk.Toplevel()
    dialog.title("Do-Not-Combine Management")
    dialog.geometry("600x400")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Do-Not-Combine Ingredient Pairs", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # List existing DNC pairs
    dnc_frame = tk.Frame(dialog, bg=BG_COLOR)
    dnc_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

    tk.Label(dnc_frame, text="Existing DNC Pairs:", bg=BG_COLOR).pack(anchor="w")
    dnc_listbox = tk.Listbox(dnc_frame, height=8, width=80)
    dnc_listbox.pack(pady=5)

    # Load DNC pairs
    dnc_pairs = queries.get_dnc_pairs()
    for pair in dnc_pairs:
        dnc_listbox.insert(tk.END, f"{pair[0]} - {pair[1]}")

    button_frame = tk.Frame(dialog, bg=BG_COLOR)
    button_frame.pack(pady=10)

    tk.Button(button_frame, text="Add DNC Pair", bg=BTN_COLOR, fg="white",
              command=lambda: add_dnc_pair_dialog(frame, dialog)).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Remove DNC Pair", bg=BTN_COLOR, fg="white",
              command=lambda: remove_dnc_pair_dialog(frame, dialog, dnc_listbox)).pack(side=tk.LEFT, padx=5)

def create_recipe_plan_dialog(parent_frame, parent_dialog):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer' or CURRENT_USER['manufacturer_id'] is None:
        messagebox.showerror("Access Denied", "Only manufacturers can create recipe plans.")
        return
    dialog = tk.Toplevel()
    dialog.title("Create New Recipe Plan (BOM)")
    dialog.geometry("700x600")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Create New Recipe Plan (Bill of Materials)", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # Step 1: Select Product
    step1_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    step1_frame.pack(fill=tk.X, padx=15, pady=10)
    tk.Label(step1_frame, text="Step 1: Select Product Type", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))
    
    product_frame = tk.Frame(step1_frame, bg=BG_COLOR)
    product_frame.pack(padx=10, pady=(5,10))
    tk.Label(product_frame, text="Product:", bg=BG_COLOR).pack(side=tk.LEFT, padx=5)
    product_var = tk.StringVar(value="Select")
    product_menu = tk.OptionMenu(product_frame, product_var, *["Select"] + [f"{p[0]} - {p[1]}" for p in queries.products_for_dropdown()])
    product_menu.pack(side=tk.LEFT, padx=5)

    # Step 2: Add Ingredients
    step2_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    step2_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)
    tk.Label(step2_frame, text="Step 2: Add Ingredients & Quantities", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))
    
    # List of ingredients for this plan
    tk.Label(step2_frame, text="Ingredients in this BOM:", bg=BG_COLOR, font=("Segoe UI", 10)).pack(anchor="w", padx=10, pady=(5,2))
    ingredients_listbox = tk.Listbox(step2_frame, height=8, width=80)
    ingredients_listbox.pack(padx=10, pady=5)
    
    # Add ingredient controls
    add_ing_frame = tk.Frame(step2_frame, bg=BG_COLOR)
    add_ing_frame.pack(fill=tk.X, padx=10, pady=(5,10))
    
    tk.Label(add_ing_frame, text="Ingredient:", bg=BG_COLOR).grid(row=0, column=0, padx=5, pady=5)
    ingredient_var = tk.StringVar(value="Select")
    ingredient_menu = tk.OptionMenu(add_ing_frame, ingredient_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ingredient_menu.grid(row=0, column=1, padx=5, pady=5)
    
    tk.Label(add_ing_frame, text="Qty (oz):", bg=BG_COLOR).grid(row=0, column=2, padx=5, pady=5)
    qty_entry = tk.Entry(add_ing_frame, width=12)
    qty_entry.grid(row=0, column=3, padx=5, pady=5)
    
    # Store ingredients data
    ingredients_data = {}
    
    def add_ingredient_to_list():
        if ingredient_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select an ingredient")
            return
        try:
            ingredient_id = int(ingredient_var.get().split(" - ")[0])
            ingredient_name = ingredient_var.get().split(" - ")[1]
            qty = float(qty_entry.get())
            
            if qty <= 0:
                tk.messagebox.showerror("Error", "Quantity must be greater than 0")
                return
            
            ingredients_data[ingredient_id] = qty
            ingredients_listbox.insert(tk.END, f"{ingredient_id} - {ingredient_name}: {qty} oz")
            ingredient_var.set("Select")
            qty_entry.delete(0, tk.END)
        except ValueError:
            tk.messagebox.showerror("Error", "Please enter valid ingredient and quantity")
    
    def remove_ingredient_from_list():
        selection = ingredients_listbox.curselection()
        if selection:
            item = ingredients_listbox.get(selection[0])
            ingredient_id = int(item.split(" - ")[0])
            if ingredient_id in ingredients_data:
                del ingredients_data[ingredient_id]
            ingredients_listbox.delete(selection[0])
    
    tk.Button(add_ing_frame, text="Add", bg=BTN_COLOR, fg="white", command=add_ingredient_to_list).grid(row=0, column=4, padx=5, pady=5)
    tk.Button(add_ing_frame, text="Remove Selected", bg=BTN_COLOR, fg="white", command=remove_ingredient_from_list).grid(row=0, column=5, padx=5, pady=5)
    
    # Step 3: Plan settings
    step3_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    step3_frame.pack(fill=tk.X, padx=15, pady=10)
    tk.Label(step3_frame, text="Step 3: Plan Settings", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))
    
    settings_frame = tk.Frame(step3_frame, bg=BG_COLOR)
    settings_frame.pack(padx=10, pady=(5,10))
    
    tk.Label(settings_frame, text="Version Number:", bg=BG_COLOR).pack(side=tk.LEFT, padx=5)
    version_entry = tk.Entry(settings_frame, width=5)
    version_entry.insert(0, "1")
    version_entry.pack(side=tk.LEFT, padx=5)
    
    active_var = tk.BooleanVar(value=True)
    tk.Checkbutton(settings_frame, text="Set as Active Plan", variable=active_var, bg=BG_COLOR).pack(side=tk.LEFT, padx=5)
    
    def create_plan():
        if product_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select a product")
            return
        
        if not ingredients_data:
            tk.messagebox.showerror("Error", "Please add at least one ingredient to the BOM")
            return
        
        try:
            product_id = int(product_var.get().split(" - ")[0])
            version = int(version_entry.get())
            is_active = active_var.get()
            
            # Create the recipe plan
            result = queries.sp_recipe_plan_create(CURRENT_USER['manufacturer_id'], product_id, version, None, is_active)
            if isinstance(result, list) and len(result) > 0:
                plan_id = result[0][0]
                
                # Add ingredients to the plan
                all_success = True
                for ingredient_id, qty in ingredients_data.items():
                    ing_result = queries.sp_recipe_plan_add_item(plan_id, ingredient_id, qty)
                    if ing_result != "OK":
                        all_success = False
                        break
                
                if all_success:
                    tk.messagebox.showinfo("Success", f"Recipe plan created successfully!\nPlan ID: {plan_id}\nIngredients added: {len(ingredients_data)}")
                    parent_dialog.destroy()
                    dialog.destroy()
                else:
                    tk.messagebox.showerror("Error", "Plan created but some ingredients failed to add")
            else:
                tk.messagebox.showerror("Error", f"Failed to create recipe plan: {result}")
        except ValueError as e:
            tk.messagebox.showerror("Error", f"Invalid input: {e}")
    
    # Buttons
    button_frame = tk.Frame(dialog, bg=BG_COLOR)
    button_frame.pack(pady=10)
    tk.Button(button_frame, text="Create Plan", bg=BTN_COLOR, fg="white", command=create_plan).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Cancel", bg="#999", fg="white", command=lambda: dialog.destroy()).pack(side=tk.LEFT, padx=5)

def update_recipe_plan_dialog(parent_frame, parent_dialog, plans_listbox):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer':
        messagebox.showerror("Access Denied", "Only manufacturers can update recipe plans.")
        return

    selection = plans_listbox.curselection()
    if not selection:
        tk.messagebox.showerror("Error", "Please select a recipe plan to update")
        return

    plan_info = plans_listbox.get(selection[0])
    plan_id = int(plan_info.split(":")[0].replace("Plan ", ""))

    dialog = tk.Toplevel()
    dialog.title("Update Recipe Plan - Create New Version")
    dialog.geometry("800x650")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Update Recipe Plan (Create New Version)", font=("Segoe UI", 14, "bold"), bg=BG_COLOR).pack(pady=10)

    # Display current plan info
    info_frame = tk.Frame(dialog, bg=BG_COLOR, bd=1, relief="sunken")
    info_frame.pack(fill=tk.X, padx=15, pady=10)
    tk.Label(info_frame, text=f"Updating: {plan_info}", font=("Segoe UI", 10, "italic"), bg=BG_COLOR, fg="#666").pack(anchor="w", padx=10, pady=5)

    # Current ingredients section
    current_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    current_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=10)

    tk.Label(current_frame, text="Current Ingredients (in Active Version):", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))
    
    current_listbox = tk.Listbox(current_frame, height=6, width=90)
    current_listbox.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

    # Load current ingredients
    current_ingredients, _ = queries.q_recipe_plan_items(plan_id)
    if current_ingredients and len(current_ingredients) > 0 and current_ingredients[0][0] != "No data":
        for ing in current_ingredients:
            current_listbox.insert(tk.END, f"ID: {ing[0]} | {ing[1]}: {ing[2]} oz")
    else:
        current_listbox.insert(tk.END, "No ingredients in current plan")

    # Add new ingredient section
    add_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    add_frame.pack(fill=tk.X, padx=15, pady=10)
    
    tk.Label(add_frame, text="Add or Modify Ingredients:", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))

    input_frame = tk.Frame(add_frame, bg=BG_COLOR)
    input_frame.pack(padx=10, pady=(5,10))

    tk.Label(input_frame, text="Ingredient:", bg=BG_COLOR).grid(row=0, column=0, padx=5, pady=5, sticky="e")
    ingredient_var = tk.StringVar(value="Select")
    ingredient_menu = tk.OptionMenu(input_frame, ingredient_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ingredient_menu.grid(row=0, column=1, padx=5, pady=5, sticky="w")

    tk.Label(input_frame, text="Quantity (oz):", bg=BG_COLOR).grid(row=0, column=2, padx=5, pady=5, sticky="e")
    qty_entry = tk.Entry(input_frame, width=12)
    qty_entry.grid(row=0, column=3, padx=5, pady=5)

    def add_ingredient():
        if ingredient_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select an ingredient")
            return
        try:
            ingredient_id = int(ingredient_var.get().split(" - ")[0])
            ingredient_name = ingredient_var.get().split(" - ")[1]
            qty = float(qty_entry.get())
            
            if qty <= 0:
                tk.messagebox.showerror("Error", "Quantity must be greater than 0")
                return
            
            result = queries.sp_recipe_plan_add_item(plan_id, ingredient_id, qty)
            if result == "OK":
                tk.messagebox.showinfo("Success", f"Ingredient added: {ingredient_name} ({qty} oz)")
                # Refresh current ingredients
                current_listbox.delete(0, tk.END)
                current_ingredients, _ = queries.q_recipe_plan_items(plan_id)
                if current_ingredients and len(current_ingredients) > 0 and current_ingredients[0][0] != "No data":
                    for ing in current_ingredients:
                        current_listbox.insert(tk.END, f"ID: {ing[0]} | {ing[1]}: {ing[2]} oz")
                ingredient_var.set("Select")
                qty_entry.delete(0, tk.END)
            else:
                tk.messagebox.showerror("Error", result)
        except ValueError:
            tk.messagebox.showerror("Error", "Please enter valid ingredient and quantity")

    tk.Button(input_frame, text="Add Ingredient", bg=BTN_COLOR, fg="white", command=add_ingredient).grid(row=0, column=4, padx=5, pady=5)

    # Version settings
    version_frame = tk.Frame(dialog, bg=BG_COLOR, bd=2, relief="ridge")
    version_frame.pack(fill=tk.X, padx=15, pady=10)
    
    tk.Label(version_frame, text="Save as New Version:", font=("Segoe UI", 11, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(anchor="w", padx=10, pady=(5,0))
    
    version_settings = tk.Frame(version_frame, bg=BG_COLOR)
    version_settings.pack(padx=10, pady=(5,10))
    
    new_version_var = tk.BooleanVar(value=True)
    tk.Checkbutton(version_settings, text="Create new version (keeps current version for history)", variable=new_version_var, bg=BG_COLOR, font=("Segoe UI", 10)).pack(anchor="w", pady=5)
    
    set_active_var = tk.BooleanVar(value=True)
    tk.Checkbutton(version_settings, text="Set this version as the active plan for production", variable=set_active_var, bg=BG_COLOR, font=("Segoe UI", 10)).pack(anchor="w", pady=5)

    def update_plan():
        if not new_version_var.get():
            if not tk.messagebox.askyesno("Confirm", "Updating without creating a new version will overwrite the current plan.\nContinue?"):
                return
        
        # Get all current ingredients
        json_items = []
        current_ingredients, _ = queries.q_recipe_plan_items(plan_id)
        if current_ingredients and len(current_ingredients) > 0 and current_ingredients[0][0] != "No data":
            for ing in current_ingredients:
                json_items.append({"ingredient_id": ing[0], "quantity_required_oz": ing[2]})

        result = queries.sp_recipe_plan_update(plan_id, json_items if json_items else None, new_version_var.get())
        
        if result and len(result) > 0:
            new_plan_id = result[0][0]
            
            # If user wants to set as active and a new version was created
            if set_active_var.get() and new_version_var.get():
                # Get product_id from current plan
                sql = "SELECT product_id FROM RECIPE_PLANS WHERE plan_id = ?"
                product_rows, _ = queries._run_query(sql, params=(plan_id,), columns=[])
                if product_rows and product_rows[0][0] != "No data":
                    product_id = product_rows[0][0]
                    queries.sp_recipe_plan_set_active(product_id, new_plan_id)
                    tk.messagebox.showinfo("Success", f"New version created (ID: {new_plan_id}) and set as active!")
                else:
                    tk.messagebox.showinfo("Success", f"New version created (ID: {new_plan_id})")
            else:
                tk.messagebox.showinfo("Success", f"Plan updated successfully!\nNew plan ID: {new_plan_id}")
            
            parent_dialog.destroy()
            dialog.destroy()
        else:
            tk.messagebox.showerror("Error", f"Failed to update plan: {result}")

    # Buttons
    button_frame = tk.Frame(dialog, bg=BG_COLOR)
    button_frame.pack(pady=10)
    tk.Button(button_frame, text="Save Changes", bg=BTN_COLOR, fg="white", command=update_plan).pack(side=tk.LEFT, padx=5)
    tk.Button(button_frame, text="Cancel", bg="#999", fg="white", command=lambda: dialog.destroy()).pack(side=tk.LEFT, padx=5)

def set_active_plan_dialog(parent_frame, parent_dialog, plans_listbox):
    if CURRENT_USER is None or CURRENT_USER['role'] != 'Manufacturer':
        messagebox.showerror("Access Denied", "Only manufacturers can set active plans.")
        return

    selection = plans_listbox.curselection()
    if not selection:
        tk.messagebox.showerror("Error", "Please select a recipe plan to set as active")
        return

    plan_info = plans_listbox.get(selection[0])
    plan_id = int(plan_info.split(":")[0].replace("Plan ", ""))
    product_name = plan_info.split(": ")[1].split(" - ")[0]

    if tk.messagebox.askyesno("Confirm", f"Set plan {plan_id} for {product_name} as active?"):
        result = queries.sp_recipe_plan_set_active(int(plan_info.split("Product ")[1].split(" - ")[0]), plan_id)
        tk.messagebox.showinfo("Success", "Plan set as active")
        parent_dialog.destroy()

def view_plan_details_dialog(parent_frame, parent_dialog, plans_listbox):
    selection = plans_listbox.curselection()
    if not selection:
        tk.messagebox.showerror("Error", "Please select a recipe plan to view")
        return

    plan_info = plans_listbox.get(selection[0])
    plan_id = int(plan_info.split(":")[0].replace("Plan ", ""))

    # Show plan details in the parent frame
    show_table(parent_frame, *queries.q_recipe_plan_items(plan_id))
    parent_dialog.destroy()

def add_dnc_pair_dialog(parent_frame, parent_dialog):
    dialog = tk.Toplevel()
    dialog.title("Add DNC Pair")
    dialog.geometry("400x200")
    dialog.config(bg=BG_COLOR)

    tk.Label(dialog, text="Select First Ingredient:", bg=BG_COLOR).grid(row=0, column=0, padx=10, pady=5)
    ing1_var = tk.StringVar()
    ing1_menu = tk.OptionMenu(dialog, ing1_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ing1_menu.grid(row=0, column=1, padx=10, pady=5)

    tk.Label(dialog, text="Select Second Ingredient:", bg=BG_COLOR).grid(row=1, column=0, padx=10, pady=5)
    ing2_var = tk.StringVar()
    ing2_menu = tk.OptionMenu(dialog, ing2_var, *["Select"] + [f"{i[0]} - {i[1]}" for i in queries.ingredients_for_dropdown()])
    ing2_menu.grid(row=1, column=1, padx=10, pady=5)

    def add_pair():
        if ing1_var.get() == "Select" or ing2_var.get() == "Select":
            tk.messagebox.showerror("Error", "Please select both ingredients")
            return
        ing1_id = int(ing1_var.get().split(" - ")[0])
        ing2_id = int(ing2_var.get().split(" - ")[0])

        if ing1_id == ing2_id:
            tk.messagebox.showerror("Error", "Cannot create DNC pair with same ingredient")
            return

        result = queries.add_dnc_pair(ing1_id, ing2_id)
        if result == "OK":
            tk.messagebox.showinfo("Success", "DNC pair added")
            parent_dialog.destroy()
            dialog.destroy()
        else:
            tk.messagebox.showerror("Error", result)

    tk.Button(dialog, text="Add Pair", bg=BTN_COLOR, fg="white", command=add_pair).grid(row=2, column=0, columnspan=2, pady=10)

def remove_dnc_pair_dialog(parent_frame, parent_dialog, dnc_listbox):
    selection = dnc_listbox.curselection()
    if not selection:
        tk.messagebox.showerror("Error", "Please select a DNC pair to remove")
        return

    pair_info = dnc_listbox.get(selection[0])
    ing1_name, ing2_name = pair_info.split(" - ")

    if tk.messagebox.askyesno("Confirm", f"Remove DNC pair: {ing1_name} - {ing2_name}?"):
        result = queries.remove_dnc_pair(ing1_name, ing2_name)
        if result == "OK":
            tk.messagebox.showinfo("Success", "DNC pair removed")
            parent_dialog.destroy()
        else:
            tk.messagebox.showerror("Error", result)

# ------------------------------
# Main GUI
# ------------------------------
def main_gui(role):
    root = tk.Tk()
    root.title("Food / Ingredient Management System")
    root.geometry("1100x750")
    root.config(bg=BG_COLOR)

    tk.Label(root, text="Food / Ingredient Management System",
             font=("Segoe UI", 20, "bold"), bg=BG_COLOR, fg=HEADING_COLOR).pack(pady=20)

    menu_frame = tk.Frame(root, bg=BG_COLOR)
    menu_frame.pack(pady=5)

    content_frame = tk.Frame(root, bg=BG_COLOR)
    content_frame.pack(fill=tk.BOTH, expand=True)

    # ------------------------
    # Role Buttons (conditional)
    # ------------------------
    if role == "Admin":
        tk.Button(menu_frame, text="Manufacturer", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: manufacturer_menu(content_frame)).pack(side="left", padx=5)
        tk.Button(menu_frame, text="Supplier", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: supplier_menu(content_frame)).pack(side="left", padx=5)
        tk.Button(menu_frame, text="Viewer", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: viewer_menu(content_frame)).pack(side="left", padx=5)
        tk.Button(menu_frame, text="View Queries", bg=BTN_COLOR, fg="white", width=20,
              font=("Segoe UI", 10, "bold"),
              command=lambda: view_queries_menu(content_frame)).pack(side="left", padx=5)

        # Default menu for admin
        manufacturer_menu(content_frame)

    elif role == "Manufacturer":
        tk.Button(menu_frame, text="Manufacturer", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: manufacturer_menu(content_frame)).pack(side="left", padx=5)
        manufacturer_menu(content_frame)

    elif role == "Supplier":
        tk.Button(menu_frame, text="Supplier", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: supplier_menu(content_frame)).pack(side="left", padx=5)
        supplier_menu(content_frame)

    elif role in ("Viewer", "Customer"):
        tk.Button(menu_frame, text="Viewer", bg=BTN_COLOR, fg="white", width=20,
                  font=("Segoe UI", 10, "bold"),
                  command=lambda: viewer_menu(content_frame)).pack(side="left", padx=5)
        viewer_menu(content_frame)

    else:
        tk.Label(content_frame, text="Select a role to begin.",
                 font=("Segoe UI", 13), bg=BG_COLOR, fg=TXT_COLOR).pack(pady=20)

    # Exit button always visible
    tk.Button(menu_frame, text="Exit", bg=BTN_COLOR, fg="white", width=20,
              font=("Segoe UI", 10, "bold"), command=root.quit).pack(side="left", padx=5)

    root.mainloop()

if __name__ == "__main__":
    root.mainloop()