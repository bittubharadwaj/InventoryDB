-- Create a APP_USERS table to store application users
-- Columns:
-- username (PK), password_hash (bcrypt), role, manufacturer_id (FK), supplier_id (FK), created_at

CREATE TABLE IF NOT EXISTS APP_USERS (
    username VARCHAR(100) NOT NULL PRIMARY KEY,
    password_hash VARCHAR(200) NOT NULL,
    role VARCHAR(32) NOT NULL,
    manufacturer_id INT NULL,
    supplier_id INT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_app_users_manufacturer FOREIGN KEY (manufacturer_id) REFERENCES MANUFACTURERS(manufacturer_id),
    CONSTRAINT fk_app_users_supplier FOREIGN KEY (supplier_id) REFERENCES SUPPLIERS(supplier_id)
);

-- Indexes for lookups
CREATE INDEX IF NOT EXISTS idx_app_users_role ON APP_USERS(role);
