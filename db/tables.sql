/* =========================================================
   INVENTORY APP — COMPLETE MARIA DB SCRIPT
   - Schema (tables)
   - Helper functions
   - Views
   - Procedures
   - Triggers
   MariaDB-friendly (no JSON_TABLE)
   ========================================================= */

SET NAMES utf8mb4;
SET time_zone = '+00:00';
SET sql_mode = 'STRICT_ALL_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION';

SET FOREIGN_KEY_CHECKS = 0;

-- Drop triggers first
DROP TRIGGER IF EXISTS trg_set_lot_number;
DROP TRIGGER IF EXISTS trg_prevent_expired_consumption;
DROP TRIGGER IF EXISTS trg_onhand_after_receipt;
DROP TRIGGER IF EXISTS trg_onhand_after_consumption;
DROP TRIGGER IF EXISTS trg_onhand_adjustment;

-- Drop routines (safe to drop even if they don't exist)
DROP FUNCTION IF EXISTS fn_make_ingredient_lot_number;
DROP FUNCTION IF EXISTS fn_plan_has_dnc_pairs;
DROP FUNCTION IF EXISTS fn_consumptions_have_dnc;

DROP PROCEDURE IF EXISTS q_supplier_supplied_ingredients;
DROP PROCEDURE IF EXISTS q_supplier_formulations;
DROP PROCEDURE IF EXISTS q_supplier_dnc_for_supplied;
DROP PROCEDURE IF EXISTS sp_supplier_define_ingredient;
DROP PROCEDURE IF EXISTS sp_supplier_update_formulation;
DROP PROCEDURE IF EXISTS sp_supplier_intake_ingredient_batch;
DROP PROCEDURE IF EXISTS q_supplier_batches;

DROP PROCEDURE IF EXISTS sp_product_create;
DROP PROCEDURE IF EXISTS sp_product_update;
DROP PROCEDURE IF EXISTS q_products_by_manufacturer;
DROP PROCEDURE IF EXISTS sp_recipe_plan_create;
DROP PROCEDURE IF EXISTS sp_recipe_plan_add_item;
DROP PROCEDURE IF EXISTS sp_recipe_plan_update;
DROP PROCEDURE IF EXISTS sp_recipe_plan_set_active;
DROP PROCEDURE IF EXISTS q_recipe_plan_items;

DROP PROCEDURE IF EXISTS sp_create_product_batch;
DROP PROCEDURE IF EXISTS q_batch_cost_summary;

DROP PROCEDURE IF EXISTS sp_traceability;
DROP PROCEDURE IF EXISTS q_onhand_by_item_or_lot;
DROP PROCEDURE IF EXISTS q_nearly_out_of_stock;
DROP PROCEDURE IF EXISTS q_almost_expired_lots;

DROP PROCEDURE IF EXISTS q_browse_products;
DROP PROCEDURE IF EXISTS q_product_with_ingredients;
DROP PROCEDURE IF EXISTS q_compare_products_for_dnc;
DROP PROCEDURE IF EXISTS sp_validate_dnc_on_save_plan;
DROP PROCEDURE IF EXISTS sp_validate_dnc_on_post_batch;

-- Drop views
DROP VIEW IF EXISTS v_active_supplier_formulations;
DROP VIEW IF EXISTS v_product_bom_flat;
DROP VIEW IF EXISTS v_browse_products;

-- Drop tables (bottom-up)
DROP TABLE IF EXISTS BATCH_CONSUMPTION;
DROP TABLE IF EXISTS PRODUCT_BATCHES;
DROP TABLE IF EXISTS INGREDIENT_BATCHES;
DROP TABLE IF EXISTS SUPPLIER_FORMULATION_MATERIALS;
DROP TABLE IF EXISTS SUPPLIER_FORMULATIONS;
DROP TABLE IF EXISTS RECIPE_INGREDIENTS;
DROP TABLE IF EXISTS RECIPE_PLANS;
DROP TABLE IF EXISTS PRODUCTS;
DROP TABLE IF EXISTS INGREDIENT_COMPOSITION;
DROP TABLE IF EXISTS INGREDIENTS;
DROP TABLE IF EXISTS DO_NOT_COMBINE;
DROP TABLE IF EXISTS CATEGORIES;
DROP TABLE IF EXISTS MANUFACTURERS;
DROP TABLE IF EXISTS SUPPLIERS;
DROP TABLE IF EXISTS USERS;

SET FOREIGN_KEY_CHECKS = 1;

------------------------------------------------------------
-- 1) TABLES
------------------------------------------------------------

CREATE TABLE USERS (
    user_id    VARCHAR(10) PRIMARY KEY,
    username   VARCHAR(50) NOT NULL UNIQUE,
    first_name VARCHAR(50),
    last_name  VARCHAR(50),
    role_code  ENUM('Manufacturer', 'Supplier', 'Viewer') NOT NULL,
    password   VARCHAR(255) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE SUPPLIERS (
    supplier_id   INT AUTO_INCREMENT PRIMARY KEY,
    supplier_name VARCHAR(100) NOT NULL,
    user_id       VARCHAR(10),
    CONSTRAINT fk_suppliers_user
      FOREIGN KEY (user_id) REFERENCES USERS(user_id)
      ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE MANUFACTURERS (
    manufacturer_id   INT AUTO_INCREMENT PRIMARY KEY,
    manufacturer_name VARCHAR(100) NOT NULL,
    user_id           VARCHAR(10),
    CONSTRAINT fk_manufacturers_user
      FOREIGN KEY (user_id) REFERENCES USERS(user_id)
      ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE CATEGORIES (
    category_id   INT AUTO_INCREMENT PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE INGREDIENTS (
    ingredient_id   INT AUTO_INCREMENT PRIMARY KEY,
    ingredient_name VARCHAR(100) NOT NULL UNIQUE,
    type            ENUM('ATOMIC', 'COMPOUND') NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE INGREDIENT_COMPOSITION (
    parent_ingredient_id INT NOT NULL,
    child_ingredient_id  INT NOT NULL,
    quantity_required_oz DECIMAL(10,2),
    PRIMARY KEY (parent_ingredient_id, child_ingredient_id),
    CONSTRAINT fk_ic_parent FOREIGN KEY (parent_ingredient_id)
      REFERENCES INGREDIENTS(ingredient_id),
    CONSTRAINT fk_ic_child FOREIGN KEY (child_ingredient_id)
      REFERENCES INGREDIENTS(ingredient_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE PRODUCTS (
  product_id            INT AUTO_INCREMENT PRIMARY KEY,
  product_number        VARCHAR(50),
  product_name          VARCHAR(100) NOT NULL,
  category_id           INT NOT NULL,
  manufacturer_id       INT NOT NULL,
  standard_batch_units  INT NOT NULL,
  CONSTRAINT fk_products_category
    FOREIGN KEY (category_id)
    REFERENCES CATEGORIES(category_id),
  CONSTRAINT fk_products_manufacturer
    FOREIGN KEY (manufacturer_id) REFERENCES MANUFACTURERS(manufacturer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE RECIPE_PLANS (
  plan_id         INT AUTO_INCREMENT PRIMARY KEY,
  manufacturer_id INT NOT NULL,
  product_id      INT NOT NULL,
  version_number  INT NOT NULL,
  created_date    DATE NOT NULL,
  is_active       BOOLEAN DEFAULT TRUE,
  CONSTRAINT fk_rp_manufacturer FOREIGN KEY (manufacturer_id)
    REFERENCES MANUFACTURERS(manufacturer_id),
  CONSTRAINT fk_rp_product FOREIGN KEY (product_id)
    REFERENCES PRODUCTS(product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE RECIPE_INGREDIENTS (
  plan_id              INT,
  ingredient_id        INT,
  quantity_required_oz DECIMAL(10,2) NOT NULL,
  PRIMARY KEY (plan_id, ingredient_id),
  CONSTRAINT fk_ri_plan FOREIGN KEY (plan_id)
    REFERENCES RECIPE_PLANS(plan_id),
  CONSTRAINT fk_ri_ingredient FOREIGN KEY (ingredient_id)
    REFERENCES INGREDIENTS(ingredient_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE SUPPLIER_FORMULATIONS (
    formulation_id  INT AUTO_INCREMENT PRIMARY KEY,
    supplier_id     INT NOT NULL,
    ingredient_id   INT NOT NULL,
    version_no      VARCHAR(20) NOT NULL,
    pack_size_oz    DECIMAL(10,2) NOT NULL,
    price_per_pack  DECIMAL(10,2) NOT NULL,
    effective_start DATE NOT NULL,
    effective_end   DATE,
    is_active       BOOLEAN,
    CHECK (pack_size_oz > 0),
    CHECK (price_per_pack >= 0),
    CHECK (effective_end IS NULL OR effective_start <= effective_end),
    CONSTRAINT fk_sf_supplier FOREIGN KEY (supplier_id)
      REFERENCES SUPPLIERS(supplier_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_sf_ingredient FOREIGN KEY (ingredient_id)
      REFERENCES INGREDIENTS(ingredient_id) ON DELETE CASCADE ON UPDATE CASCADE,
    UNIQUE (supplier_id, ingredient_id, version_no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE SUPPLIER_FORMULATION_MATERIALS (
  formulation_id INT,
  ingredient_id  INT,
  quantity_oz    DECIMAL(10,2),
  PRIMARY KEY (formulation_id, ingredient_id),
  CHECK (quantity_oz > 0),
  CONSTRAINT fk_sfm_formulation FOREIGN KEY (formulation_id)
    REFERENCES SUPPLIER_FORMULATIONS(formulation_id) ON DELETE CASCADE,
  CONSTRAINT fk_sfm_ingredient FOREIGN KEY (ingredient_id)
    REFERENCES INGREDIENTS(ingredient_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE INGREDIENT_BATCHES (
  ingredient_batch_id   VARCHAR(50),
  ingredient_id         INT NOT NULL,
  supplier_id           INT NOT NULL,
  lot_number            VARCHAR(150) NOT NULL UNIQUE,
  quantity_received_oz  DECIMAL(10,2),
  quantity_on_hand_oz   DECIMAL(10,2),
  unit_cost_per_oz      DECIMAL(10,4),
  formulation_id        INT,
  received_date         DATE,
  expiration_date       DATE,
  CHECK (quantity_received_oz >= 0),
  CHECK (quantity_on_hand_oz >= 0),
  CHECK (quantity_on_hand_oz <= quantity_received_oz),
  CHECK (unit_cost_per_oz >= 0),
  PRIMARY KEY (lot_number),
  CONSTRAINT fk_ib_ingredient FOREIGN KEY (ingredient_id)
    REFERENCES INGREDIENTS(ingredient_id),
  CONSTRAINT fk_ib_supplier FOREIGN KEY (supplier_id)
    REFERENCES SUPPLIERS(supplier_id),
  CONSTRAINT fk_ib_formulation FOREIGN KEY (formulation_id)
    REFERENCES SUPPLIER_FORMULATIONS(formulation_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE PRODUCT_BATCHES (
  product_batch_id        VARCHAR(50) PRIMARY KEY,   -- external id
  product_id              INT NOT NULL,
  manufacturer_id         INT NOT NULL,
  plan_id                 INT NOT NULL,
  lot_number              VARCHAR(150) UNIQUE,       -- internal product lot (used in consumption)
  quantity_produced_units INT NOT NULL,
  total_cost              DECIMAL(18,4) NOT NULL,
  cost_per_unit           DECIMAL(18,6) NOT NULL,
  production_date         DATE,
  expiration_date         DATE,
  CHECK (quantity_produced_units > 0),
  CHECK (total_cost >= 0),
  CHECK (cost_per_unit >= 0),
  CONSTRAINT fk_pb_product FOREIGN KEY (product_id)
    REFERENCES PRODUCTS(product_id),
  CONSTRAINT fk_pb_manufacturer FOREIGN KEY (manufacturer_id)
    REFERENCES MANUFACTURERS(manufacturer_id),
  CONSTRAINT fk_pb_plan FOREIGN KEY (plan_id)
    REFERENCES RECIPE_PLANS(plan_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE BATCH_CONSUMPTION (
    product_batch_id       VARCHAR(150) NOT NULL,  -- stores PRODUCT_BATCHES.lot_number
    ingredient_batch_id    VARCHAR(150) NOT NULL,  -- stores INGREDIENT_BATCHES.lot_number
    quantity_consumed_oz   DECIMAL(10,2) NOT NULL,
    unit_cost_snapshot     DECIMAL(10,4) NOT NULL,
    extended_cost_snapshot DECIMAL(18,4) NOT NULL,
    consumption_date       DATE NOT NULL,
    CHECK (quantity_consumed_oz > 0),
    CHECK (unit_cost_snapshot >= 0),
    CHECK (extended_cost_snapshot >= 0),
    PRIMARY KEY (product_batch_id, ingredient_batch_id),
    CONSTRAINT fk_bc_product_lot FOREIGN KEY (product_batch_id)
      REFERENCES PRODUCT_BATCHES(lot_number) ON DELETE CASCADE,
    CONSTRAINT fk_bc_ingredient_lot FOREIGN KEY (ingredient_batch_id)
      REFERENCES INGREDIENT_BATCHES(lot_number) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE DO_NOT_COMBINE (
    rule_id         INT AUTO_INCREMENT PRIMARY KEY,
    ingredient_id_a INT NOT NULL,
    ingredient_id_b INT NOT NULL,
    created_date    DATE,
    CHECK (ingredient_id_a <> ingredient_id_b),
    CONSTRAINT fk_dnc_a FOREIGN KEY (ingredient_id_a)
      REFERENCES INGREDIENTS(ingredient_id),
    CONSTRAINT fk_dnc_b FOREIGN KEY (ingredient_id_b)
      REFERENCES INGREDIENTS(ingredient_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

------------------------------------------------------------
-- 2) HELPER FUNCTION(S)
------------------------------------------------------------

DELIMITER $$

DROP FUNCTION IF EXISTS fn_make_ingredient_lot_number $$
CREATE FUNCTION fn_make_ingredient_lot_number(
    p_ingredient_id INT,
    p_supplier_id   INT,
    p_ingredient_batch_id VARCHAR(50)
) RETURNS VARCHAR(150) DETERMINISTIC
BEGIN
  RETURN CONCAT(p_ingredient_id, '-', p_supplier_id, '-', p_ingredient_batch_id);
END $$

------------------------------------------------------------
-- 3) VIEWS
------------------------------------------------------------

DROP VIEW IF EXISTS v_active_supplier_formulations $$
CREATE VIEW v_active_supplier_formulations AS
SELECT sf.*
FROM SUPPLIER_FORMULATIONS sf
WHERE (sf.effective_start IS NULL OR sf.effective_start <= CURDATE())
  AND (sf.effective_end   IS NULL OR sf.effective_end   >= CURDATE())
  AND (sf.is_active IS TRUE) $$

DROP VIEW IF EXISTS v_product_bom_flat $$
CREATE VIEW v_product_bom_flat AS
SELECT
  rp.product_id,
  rp.plan_id,
  ri.ingredient_id                 AS compound_id,
  i.ingredient_name                AS compound_name,
  ri.quantity_required_oz          AS compound_qty_oz_per_unit,
  CASE WHEN i.type='ATOMIC' THEN i.ingredient_id ELSE sm.ingredient_id END AS material_id,
  CASE WHEN i.type='ATOMIC' THEN i.ingredient_name ELSE im.ingredient_name END AS material_name,
  CASE
     WHEN i.type='ATOMIC' THEN ri.quantity_required_oz
     ELSE ROUND(ri.quantity_required_oz * (sm.quantity_oz / NULLIF(sf.pack_size_oz,0)), 4)
  END AS material_contribution_oz
FROM RECIPE_PLANS rp
JOIN RECIPE_INGREDIENTS ri ON ri.plan_id = rp.plan_id
JOIN INGREDIENTS i          ON i.ingredient_id = ri.ingredient_id
LEFT JOIN v_active_supplier_formulations sf
       ON sf.ingredient_id = i.ingredient_id
LEFT JOIN SUPPLIER_FORMULATION_MATERIALS sm
       ON sm.formulation_id = sf.formulation_id
LEFT JOIN INGREDIENTS im
       ON im.ingredient_id = sm.ingredient_id $$

DROP VIEW IF EXISTS v_browse_products $$
CREATE VIEW v_browse_products AS
SELECT m.manufacturer_name,
       c.category_name,
       p.product_id,
       p.product_number,
       p.product_name
FROM PRODUCTS p
JOIN MANUFACTURERS m ON m.manufacturer_id = p.manufacturer_id
JOIN CATEGORIES   c ON c.category_id = p.category_id $$

------------------------------------------------------------
-- 4) SUPPLIER — QUERIES & MAINTENANCE
------------------------------------------------------------

DROP PROCEDURE IF EXISTS q_supplier_supplied_ingredients $$
CREATE PROCEDURE q_supplier_supplied_ingredients(IN p_supplier_id INT)
BEGIN
  SELECT s.supplier_name,
         i.ingredient_id, i.ingredient_name,
         c.category_name
  FROM SUPPLIERS s
  JOIN SUPPLIER_FORMULATIONS sf ON sf.supplier_id = s.supplier_id
  JOIN INGREDIENTS i            ON i.ingredient_id = sf.ingredient_id
  LEFT JOIN CATEGORIES c        ON c.category_id = (
        SELECT p.category_id
        FROM PRODUCTS p
        JOIN RECIPE_PLANS rp ON rp.product_id = p.product_id AND rp.is_active = TRUE
        JOIN RECIPE_INGREDIENTS ri ON ri.plan_id = rp.plan_id AND ri.ingredient_id = i.ingredient_id
        LIMIT 1
  )
  WHERE s.supplier_id = p_supplier_id
  GROUP BY s.supplier_name, i.ingredient_id, i.ingredient_name, c.category_name
  ORDER BY i.ingredient_name;
END $$

DROP PROCEDURE IF EXISTS q_supplier_formulations $$
CREATE PROCEDURE q_supplier_formulations(IN p_supplier_id INT)
BEGIN
  SELECT sf.formulation_id, sf.ingredient_id, i.ingredient_name,
         sf.version_no, sf.pack_size_oz, sf.price_per_pack,
         sf.effective_start, sf.effective_end, sf.is_active
  FROM SUPPLIER_FORMULATIONS sf
  JOIN INGREDIENTS i ON i.ingredient_id = sf.ingredient_id
  WHERE sf.supplier_id = p_supplier_id
  ORDER BY i.ingredient_name, sf.effective_start DESC, sf.version_no DESC;
END $$

DROP PROCEDURE IF EXISTS q_supplier_dnc_for_supplied $$
CREATE PROCEDURE q_supplier_dnc_for_supplied(IN p_supplier_id INT)
BEGIN
  SELECT DISTINCT
         iA.ingredient_id, iA.ingredient_name,
         iB.ingredient_id AS cannot_combine_with_id,
         iB.ingredient_name AS cannot_combine_with_name
  FROM SUPPLIER_FORMULATIONS sfA
  JOIN INGREDIENTS iA ON iA.ingredient_id = sfA.ingredient_id
  JOIN DO_NOT_COMBINE dnc
    ON (dnc.ingredient_id_a = iA.ingredient_id OR dnc.ingredient_id_b = iA.ingredient_id)
  JOIN INGREDIENTS iB
    ON iB.ingredient_id = CASE
         WHEN dnc.ingredient_id_a = iA.ingredient_id THEN dnc.ingredient_id_b
         ELSE dnc.ingredient_id_a
       END
  WHERE sfA.supplier_id = p_supplier_id
  ORDER BY iA.ingredient_name, iB.ingredient_name;
END $$

DROP PROCEDURE IF EXISTS sp_supplier_define_ingredient $$
CREATE PROCEDURE sp_supplier_define_ingredient(
    IN  p_supplier_id INT,
    IN  p_ingredient_name VARCHAR(100),
    IN  p_ingredient_type VARCHAR(10),
    IN  p_version_no   VARCHAR(20),
    IN  p_pack_size_oz DECIMAL(10,2),
    IN  p_price_per_pack DECIMAL(10,2),
    IN  p_effective_start DATE,
    IN  p_effective_end   DATE,
    IN  p_is_active TINYINT(1),
    IN  p_json_children JSON   -- [{child_ingredient_id, quantity_oz}, ...]
)
BEGIN
  DECLARE v_ing_id INT;
  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_child_id INT;
  DECLARE v_qty DECIMAL(10,2);

  -- ensure ingredient exists
  SELECT ingredient_id INTO v_ing_id
  FROM INGREDIENTS
  WHERE UPPER(ingredient_name) = UPPER(p_ingredient_name)
  LIMIT 1;

  IF v_ing_id IS NULL THEN
    INSERT INTO INGREDIENTS(ingredient_name, type)
    VALUES (p_ingredient_name, UPPER(p_ingredient_type));
    SET v_ing_id = LAST_INSERT_ID();
  ELSE
    UPDATE INGREDIENTS
    SET type = UPPER(p_ingredient_type)
    WHERE ingredient_id = v_ing_id;
  END IF;

  -- deactivate other active formulations if new one is active
  IF p_is_active THEN
    UPDATE SUPPLIER_FORMULATIONS
      SET is_active = FALSE,
          effective_end = IF(effective_end IS NULL OR effective_end > CURDATE(),
                             CURDATE() - INTERVAL 1 DAY,
                             effective_end)
    WHERE supplier_id = p_supplier_id
      AND ingredient_id = v_ing_id
      AND is_active = TRUE;
  END IF;

  -- insert new formulation
  INSERT INTO SUPPLIER_FORMULATIONS
    (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack,
     effective_start, effective_end, is_active)
  VALUES
    (p_supplier_id, v_ing_id, p_version_no, p_pack_size_oz, p_price_per_pack,
     COALESCE(p_effective_start, CURDATE()), p_effective_end, p_is_active);

  SET @new_formulation_id := LAST_INSERT_ID();

  -- if compound, populate children from JSON
  IF UPPER(p_ingredient_type) = 'COMPOUND' AND p_json_children IS NOT NULL
     AND JSON_LENGTH(p_json_children) > 0 THEN

    DELETE FROM SUPPLIER_FORMULATION_MATERIALS
    WHERE formulation_id = @new_formulation_id;

    SET v_len = JSON_LENGTH(p_json_children);
    SET v_i = 0;
    WHILE v_i < v_len DO
      SET v_child_id = CAST(
                         JSON_UNQUOTE(
                           JSON_EXTRACT(p_json_children,
                             CONCAT('$[', v_i, '].child_ingredient_id'))
                         ) AS SIGNED
                       );
      SET v_qty = CAST(
                    JSON_UNQUOTE(
                      JSON_EXTRACT(p_json_children,
                        CONCAT('$[', v_i, '].quantity_oz'))
                    ) AS DECIMAL(10,2)
                  );
      IF v_child_id IS NOT NULL AND v_qty IS NOT NULL THEN
        INSERT INTO SUPPLIER_FORMULATION_MATERIALS(formulation_id, ingredient_id, quantity_oz)
        VALUES (@new_formulation_id, v_child_id, v_qty);
      END IF;

      SET v_i = v_i + 1;
    END WHILE;
  END IF;

  SELECT v_ing_id AS ingredient_id, @new_formulation_id AS formulation_id;
END $$

DROP PROCEDURE IF EXISTS sp_supplier_update_formulation $$
CREATE PROCEDURE sp_supplier_update_formulation(
    IN  p_formulation_id INT,
    IN  p_version_no   VARCHAR(20),
    IN  p_pack_size_oz DECIMAL(10,2),
    IN  p_price_per_pack DECIMAL(10,2),
    IN  p_effective_start DATE,
    IN  p_effective_end   DATE,
    IN  p_is_active TINYINT(1),
    IN  p_json_children JSON
)
BEGIN
  DECLARE v_supplier_id INT;
  DECLARE v_ingredient_id INT;
  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_child_id INT;
  DECLARE v_qty DECIMAL(10,2);

  SELECT supplier_id, ingredient_id
    INTO v_supplier_id, v_ingredient_id
  FROM SUPPLIER_FORMULATIONS
  WHERE formulation_id = p_formulation_id;

  IF p_is_active THEN
    UPDATE SUPPLIER_FORMULATIONS
      SET is_active = FALSE,
          effective_end = IF(effective_end IS NULL OR effective_end > CURDATE(),
                             CURDATE() - INTERVAL 1 DAY,
                             effective_end)
    WHERE supplier_id = v_supplier_id
      AND ingredient_id = v_ingredient_id
      AND is_active = TRUE;
  END IF;

  INSERT INTO SUPPLIER_FORMULATIONS
    (supplier_id, ingredient_id, version_no, pack_size_oz, price_per_pack,
     effective_start, effective_end, is_active)
  SELECT supplier_id, ingredient_id, p_version_no, p_pack_size_oz, p_price_per_pack,
         COALESCE(p_effective_start, CURDATE()), p_effective_end, p_is_active
  FROM SUPPLIER_FORMULATIONS
  WHERE formulation_id = p_formulation_id;

  SET @new_formulation_id := LAST_INSERT_ID();

  IF p_json_children IS NOT NULL AND JSON_LENGTH(p_json_children) > 0 THEN
    DELETE FROM SUPPLIER_FORMULATION_MATERIALS
    WHERE formulation_id = @new_formulation_id;

    SET v_len = JSON_LENGTH(p_json_children);
    SET v_i = 0;
    WHILE v_i < v_len DO
      SET v_child_id = CAST(
                         JSON_UNQUOTE(
                           JSON_EXTRACT(p_json_children,
                             CONCAT('$[', v_i, '].child_ingredient_id'))
                         ) AS SIGNED
                       );
      SET v_qty = CAST(
                    JSON_UNQUOTE(
                      JSON_EXTRACT(p_json_children,
                        CONCAT('$[', v_i, '].quantity_oz'))
                    ) AS DECIMAL(10,2)
                  );
      IF v_child_id IS NOT NULL AND v_qty IS NOT NULL THEN
        INSERT INTO SUPPLIER_FORMULATION_MATERIALS(formulation_id, ingredient_id, quantity_oz)
        VALUES (@new_formulation_id, v_child_id, v_qty);
      END IF;

      SET v_i = v_i + 1;
    END WHILE;
  END IF;

  UPDATE SUPPLIER_FORMULATIONS
  SET is_active = FALSE,
      effective_end = COALESCE(effective_end, CURDATE() - INTERVAL 1 DAY)
  WHERE formulation_id = p_formulation_id;

  SELECT @new_formulation_id AS new_formulation_id;
END $$

DROP PROCEDURE IF EXISTS sp_supplier_intake_ingredient_batch $$
CREATE PROCEDURE sp_supplier_intake_ingredient_batch(
  IN p_ingredient_id INT,
  IN p_supplier_id INT,
  IN p_ingredient_batch_id VARCHAR(50),
  IN p_quantity_received_oz DECIMAL(10,2),
  IN p_unit_cost_per_oz DECIMAL(10,4),
  IN p_received_date DATE,
  IN p_expiration_date DATE,
  IN p_formulation_id INT
)
BEGIN
  DECLARE v_lot VARCHAR(150);
  SET v_lot = fn_make_ingredient_lot_number(p_ingredient_id, p_supplier_id, p_ingredient_batch_id);

  INSERT INTO INGREDIENT_BATCHES(
    ingredient_batch_id, ingredient_id, supplier_id,
    lot_number, quantity_received_oz, quantity_on_hand_oz, unit_cost_per_oz,
    formulation_id, received_date, expiration_date
  )
  VALUES (
    p_ingredient_batch_id, p_ingredient_id, p_supplier_id,
    v_lot, p_quantity_received_oz, NULL, p_unit_cost_per_oz,
    p_formulation_id, p_received_date, p_expiration_date
  );

  SELECT v_lot AS lot_number;
END $$

DROP PROCEDURE IF EXISTS q_supplier_batches $$
CREATE PROCEDURE q_supplier_batches(
  IN p_supplier_id INT,
  IN p_date_from DATE,
  IN p_date_to DATE
)
BEGIN
  SELECT b.lot_number,
         b.ingredient_id,
         i.ingredient_name,
         b.quantity_on_hand_oz,
         b.unit_cost_per_oz,
         b.received_date,
         b.expiration_date
  FROM INGREDIENT_BATCHES b
  JOIN INGREDIENTS i ON i.ingredient_id = b.ingredient_id
  WHERE b.supplier_id = p_supplier_id
    AND (p_date_from IS NULL OR b.received_date >= p_date_from)
    AND (p_date_to   IS NULL OR b.received_date <= p_date_to)
  ORDER BY b.received_date DESC;
END $$

------------------------------------------------------------
-- 5) MANUFACTURER — PRODUCTS & PLANS
------------------------------------------------------------

DROP PROCEDURE IF EXISTS sp_product_create $$
CREATE PROCEDURE sp_product_create(
  IN p_manufacturer_id INT,
  IN p_category_id INT,
  IN p_product_number VARCHAR(50),
  IN p_product_name VARCHAR(100),
  IN p_standard_batch_units INT
)
BEGIN
  INSERT INTO PRODUCTS(product_number, product_name, category_id, manufacturer_id, standard_batch_units)
  VALUES(p_product_number, p_product_name, p_category_id, p_manufacturer_id, p_standard_batch_units);
  SELECT LAST_INSERT_ID() AS product_id;
END $$

DROP PROCEDURE IF EXISTS sp_product_update $$
CREATE PROCEDURE sp_product_update(
  IN p_product_id INT,
  IN p_category_id INT,
  IN p_product_number VARCHAR(50),
  IN p_product_name VARCHAR(100),
  IN p_standard_batch_units INT
)
BEGIN
  UPDATE PRODUCTS
  SET category_id = p_category_id,
      product_number = p_product_number,
      product_name = p_product_name,
      standard_batch_units = p_standard_batch_units
  WHERE product_id = p_product_id;
END $$

DROP PROCEDURE IF EXISTS q_products_by_manufacturer $$
CREATE PROCEDURE q_products_by_manufacturer(IN p_manufacturer_id INT)
BEGIN
  SELECT p.product_id,
         p.product_number,
         p.product_name,
         c.category_name,
         p.standard_batch_units
  FROM PRODUCTS p
  JOIN CATEGORIES c ON c.category_id = p.category_id
  WHERE p.manufacturer_id = p_manufacturer_id
  ORDER BY p.product_name;
END $$

DROP PROCEDURE IF EXISTS sp_recipe_plan_create $$
CREATE PROCEDURE sp_recipe_plan_create(
  IN p_manufacturer_id INT,
  IN p_product_id INT,
  IN p_version_number INT,
  IN p_created_date DATE,
  IN p_is_active BOOLEAN
)
BEGIN
  INSERT INTO RECIPE_PLANS(manufacturer_id, product_id, version_number, created_date, is_active)
  VALUES(p_manufacturer_id, p_product_id, p_version_number,
         COALESCE(p_created_date, CURDATE()), p_is_active);

  SET @new_plan_id := LAST_INSERT_ID();

  IF p_is_active THEN
    UPDATE RECIPE_PLANS
    SET is_active = FALSE
    WHERE product_id = p_product_id AND plan_id <> @new_plan_id;
  END IF;

  SELECT @new_plan_id AS plan_id;
END $$

DROP PROCEDURE IF EXISTS sp_recipe_plan_add_item $$
CREATE PROCEDURE sp_recipe_plan_add_item(
  IN p_plan_id INT,
  IN p_ingredient_id INT,
  IN p_qty_required_oz DECIMAL(10,2)
)
BEGIN
  INSERT INTO RECIPE_INGREDIENTS(plan_id, ingredient_id, quantity_required_oz)
  VALUES(p_plan_id, p_ingredient_id, p_qty_required_oz)
  ON DUPLICATE KEY UPDATE quantity_required_oz = VALUES(quantity_required_oz);
END $$

DROP PROCEDURE IF EXISTS sp_recipe_plan_update $$
CREATE PROCEDURE sp_recipe_plan_update(
  IN p_plan_id INT,
  IN p_json_items JSON,        -- [{ingredient_id, quantity_required_oz}, ...]
  IN p_new_version BOOLEAN
)
BEGIN
  DECLARE v_product_id INT;
  DECLARE v_manufacturer_id INT;
  DECLARE v_new_plan_id INT;

  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_ing_id INT;
  DECLARE v_qty DECIMAL(10,2);

  SELECT product_id, manufacturer_id
    INTO v_product_id, v_manufacturer_id
  FROM RECIPE_PLANS
  WHERE plan_id = p_plan_id;

  IF p_new_version THEN
    INSERT INTO RECIPE_PLANS(manufacturer_id, product_id, version_number, created_date, is_active)
    SELECT manufacturer_id,
           product_id,
           version_number + 1,
           CURDATE(),
           is_active
    FROM RECIPE_PLANS
    WHERE plan_id = p_plan_id;
    SET v_new_plan_id = LAST_INSERT_ID();
  ELSE
    SET v_new_plan_id = p_plan_id;
    DELETE FROM RECIPE_INGREDIENTS WHERE plan_id = v_new_plan_id;
  END IF;

  IF p_json_items IS NOT NULL AND JSON_LENGTH(p_json_items) > 0 THEN
    SET v_len = JSON_LENGTH(p_json_items);
    SET v_i = 0;

    WHILE v_i < v_len DO
      SET v_ing_id = CAST(
                       JSON_UNQUOTE(
                         JSON_EXTRACT(p_json_items,
                           CONCAT('$[', v_i, '].ingredient_id'))
                       ) AS SIGNED
                     );
      SET v_qty = CAST(
                    JSON_UNQUOTE(
                      JSON_EXTRACT(p_json_items,
                        CONCAT('$[', v_i, '].quantity_required_oz'))
                    ) AS DECIMAL(10,2)
                  );

      IF v_ing_id IS NOT NULL AND v_qty IS NOT NULL THEN
        INSERT INTO RECIPE_INGREDIENTS(plan_id, ingredient_id, quantity_required_oz)
        VALUES(v_new_plan_id, v_ing_id, v_qty)
        ON DUPLICATE KEY UPDATE quantity_required_oz = VALUES(quantity_required_oz);
      END IF;

      SET v_i = v_i + 1;
    END WHILE;
  END IF;

  SELECT v_new_plan_id AS out_plan_id;
END $$

DROP PROCEDURE IF EXISTS sp_recipe_plan_set_active $$
CREATE PROCEDURE sp_recipe_plan_set_active(
  IN p_product_id INT,
  IN p_plan_id INT
)
BEGIN
  UPDATE RECIPE_PLANS
  SET is_active = FALSE
  WHERE product_id = p_product_id;

  UPDATE RECIPE_PLANS
  SET is_active = TRUE
  WHERE plan_id = p_plan_id;
END $$

DROP PROCEDURE IF EXISTS q_recipe_plan_items $$
CREATE PROCEDURE q_recipe_plan_items(IN p_plan_id INT)
BEGIN
  SELECT ri.ingredient_id,
         i.ingredient_name,
         ri.quantity_required_oz
  FROM RECIPE_INGREDIENTS ri
  JOIN INGREDIENTS i ON i.ingredient_id = ri.ingredient_id
  WHERE ri.plan_id = p_plan_id
  ORDER BY i.ingredient_name;
END $$

------------------------------------------------------------
-- 6) DNC UTILITIES
------------------------------------------------------------

DROP FUNCTION IF EXISTS fn_plan_has_dnc_pairs $$
CREATE FUNCTION fn_plan_has_dnc_pairs(p_plan_id INT) RETURNS BOOLEAN DETERMINISTIC
BEGIN
  RETURN EXISTS (
    SELECT 1
    FROM (
      SELECT DISTINCT material_id
      FROM v_product_bom_flat
      WHERE plan_id = p_plan_id
    ) AS A
    JOIN DO_NOT_COMBINE D ON D.ingredient_id_a = A.material_id
    JOIN (
      SELECT DISTINCT material_id
      FROM v_product_bom_flat
      WHERE plan_id = p_plan_id
    ) AS B ON D.ingredient_id_b = B.material_id
  );
END $$

DROP PROCEDURE IF EXISTS sp_validate_dnc_on_save_plan $$
CREATE PROCEDURE sp_validate_dnc_on_save_plan(IN p_plan_id INT)
BEGIN
  SELECT DISTINCT i1.ingredient_name AS ingredient_a,
                  i2.ingredient_name AS ingredient_b
  FROM (
    SELECT DISTINCT material_id
    FROM v_product_bom_flat
    WHERE plan_id = p_plan_id
  ) AS A
  JOIN DO_NOT_COMBINE D ON D.ingredient_id_a = A.material_id
  JOIN (
    SELECT DISTINCT material_id
    FROM v_product_bom_flat
    WHERE plan_id = p_plan_id
  ) AS B ON D.ingredient_id_b = B.material_id
  JOIN INGREDIENTS i1 ON i1.ingredient_id = D.ingredient_id_a
  JOIN INGREDIENTS i2 ON i2.ingredient_id = D.ingredient_id_b;
END $$

DROP FUNCTION IF EXISTS fn_consumptions_have_dnc $$
CREATE FUNCTION fn_consumptions_have_dnc(p_json_consumptions JSON) RETURNS BOOLEAN DETERMINISTIC
BEGIN
  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_lot VARCHAR(150);

  DROP TEMPORARY TABLE IF EXISTS _lot_ing;
  CREATE TEMPORARY TABLE _lot_ing(
    ingredient_id INT PRIMARY KEY
  ) ENGINE=MEMORY;

  IF p_json_consumptions IS NOT NULL AND JSON_LENGTH(p_json_consumptions) > 0 THEN
    SET v_len = JSON_LENGTH(p_json_consumptions);
    SET v_i = 0;
    WHILE v_i < v_len DO
      SET v_lot = JSON_UNQUOTE(
                    JSON_EXTRACT(p_json_consumptions,
                                 CONCAT('$[', v_i, '].ingredient_lot_number'))
                  );
      INSERT IGNORE INTO _lot_ing(ingredient_id)
      SELECT ingredient_id
      FROM INGREDIENT_BATCHES
      WHERE lot_number = v_lot;
      SET v_i = v_i + 1;
    END WHILE;
  END IF;

  RETURN EXISTS (
    SELECT 1
    FROM _lot_ing A
    JOIN DO_NOT_COMBINE D ON D.ingredient_id_a = A.ingredient_id
    JOIN _lot_ing B ON B.ingredient_id = D.ingredient_id_b
  );
END $$

DROP PROCEDURE IF EXISTS sp_validate_dnc_on_post_batch $$
CREATE PROCEDURE sp_validate_dnc_on_post_batch(
  IN p_json_consumptions JSON
)
BEGIN
  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_lot VARCHAR(150);

  DROP TEMPORARY TABLE IF EXISTS _lot_ing2;
  CREATE TEMPORARY TABLE _lot_ing2(
    ingredient_id INT PRIMARY KEY
  ) ENGINE=MEMORY;

  IF p_json_consumptions IS NOT NULL AND JSON_LENGTH(p_json_consumptions) > 0 THEN
    SET v_len = JSON_LENGTH(p_json_consumptions);
    SET v_i = 0;
    WHILE v_i < v_len DO
      SET v_lot = JSON_UNQUOTE(
                    JSON_EXTRACT(p_json_consumptions,
                                 CONCAT('$[', v_i, '].ingredient_lot_number'))
                  );
      INSERT IGNORE INTO _lot_ing2(ingredient_id)
      SELECT ingredient_id
      FROM INGREDIENT_BATCHES
      WHERE lot_number = v_lot;
      SET v_i = v_i + 1;
    END WHILE;
  END IF;

  SELECT DISTINCT i1.ingredient_name AS ingredient_a,
                  i2.ingredient_name AS ingredient_b
  FROM _lot_ing2 A
  JOIN DO_NOT_COMBINE D ON D.ingredient_id_a = A.ingredient_id
  JOIN _lot_ing2 B ON B.ingredient_id = D.ingredient_id_b
  JOIN INGREDIENTS i1 ON i1.ingredient_id = D.ingredient_id_a
  JOIN INGREDIENTS i2 ON i2.ingredient_id = D.ingredient_id_b;
END $$

------------------------------------------------------------
-- 7) PRODUCTION & COST (FEFO)
------------------------------------------------------------

DROP PROCEDURE IF EXISTS sp_create_product_batch $$
CREATE PROCEDURE sp_create_product_batch(
  IN  p_product_id INT,
  IN  p_manufacturer_id INT,
  IN  p_plan_id INT,
  IN  p_produced_units INT,
  IN  p_batch_id VARCHAR(50),
  IN  p_production_date DATE,
  IN  p_expiration_date DATE,
  IN  p_json_consumptions JSON,    -- [{ingredient_lot_number, qty_oz}, ...]
  IN  p_auto_select_fefo TINYINT(1)
)
BEGIN
  DECLARE v_product_lot VARCHAR(150);
  DECLARE v_total_cost DECIMAL(18,4) DEFAULT 0;
  DECLARE v_missing INT DEFAULT 0;

  DECLARE v_len INT;
  DECLARE v_i INT;
  DECLARE v_lot VARCHAR(150);
  DECLARE v_qty DECIMAL(10,2);

  IF p_produced_units <= 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT='Produced units must be > 0';
  END IF;

  SET v_product_lot = CONCAT(p_product_id,'-',p_manufacturer_id,'-',p_batch_id);

  START TRANSACTION;

  INSERT INTO PRODUCT_BATCHES(
    product_batch_id, product_id, manufacturer_id, plan_id,
    lot_number, quantity_produced_units, total_cost, cost_per_unit,
    production_date, expiration_date
  )
  VALUES(
    p_batch_id, p_product_id, p_manufacturer_id, p_plan_id,
    v_product_lot, p_produced_units, 0, 0,
    p_production_date, p_expiration_date
  );

  -- Manual path
  IF (NOT p_auto_select_fefo) THEN
    IF p_json_consumptions IS NULL OR JSON_LENGTH(p_json_consumptions) = 0 THEN
      ROLLBACK;
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='No consumption lots provided.';
    END IF;

    -- build a manual table from JSON
    DROP TEMPORARY TABLE IF EXISTS _manual;
    CREATE TEMPORARY TABLE _manual(
      lot VARCHAR(150),
      qty DECIMAL(10,2)
    ) ENGINE=MEMORY;

    SET v_len = JSON_LENGTH(p_json_consumptions);
    SET v_i = 0;
    WHILE v_i < v_len DO
      SET v_lot = JSON_UNQUOTE(
                    JSON_EXTRACT(p_json_consumptions,
                                 CONCAT('$[', v_i, '].ingredient_lot_number'))
                  );
      SET v_qty = CAST(
                     JSON_UNQUOTE(
                       JSON_EXTRACT(p_json_consumptions,
                         CONCAT('$[', v_i, '].qty_oz'))
                     ) AS DECIMAL(10,2)
                   );
      INSERT INTO _manual(lot, qty) VALUES (v_lot, v_qty);
      SET v_i = v_i + 1;
    END WHILE;

    -- expired or insufficient?
    IF EXISTS (
      SELECT 1
      FROM _manual j
      JOIN INGREDIENT_BATCHES b ON b.lot_number = j.lot
      WHERE (b.expiration_date IS NOT NULL AND b.expiration_date < CURDATE())
         OR (b.quantity_on_hand_oz < j.qty)
    ) THEN
      ROLLBACK;
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='One or more selected lots are expired or insufficient.';
    END IF;

    -- DNC check using lot -> ingredient
    DROP TEMPORARY TABLE IF EXISTS _lot_ing;
    CREATE TEMPORARY TABLE _lot_ing AS
    SELECT DISTINCT b.ingredient_id
    FROM _manual j
    JOIN INGREDIENT_BATCHES b ON b.lot_number = j.lot;

    IF EXISTS (
      SELECT 1
      FROM _lot_ing A
      JOIN DO_NOT_COMBINE D ON D.ingredient_id_a = A.ingredient_id
      JOIN _lot_ing B ON B.ingredient_id = D.ingredient_id_b
      LIMIT 1
    ) THEN
      ROLLBACK;
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='DNC violation with chosen lots.';
    END IF;

    INSERT INTO BATCH_CONSUMPTION(
      product_batch_id, ingredient_batch_id,
      quantity_consumed_oz, unit_cost_snapshot,
      extended_cost_snapshot, consumption_date
    )
    SELECT v_product_lot,
           j.lot,
           j.qty,
           b.unit_cost_per_oz,
           ROUND(j.qty * b.unit_cost_per_oz, 4),
           CURDATE()
    FROM _manual j
    JOIN INGREDIENT_BATCHES b ON b.lot_number = j.lot;

  ELSE
    -- Auto FEFO path
    DROP TEMPORARY TABLE IF EXISTS _req;
    CREATE TEMPORARY TABLE _req(
      ingredient_id INT PRIMARY KEY,
      need_oz DECIMAL(18,4) NOT NULL
    ) ENGINE=MEMORY;

    INSERT INTO _req(ingredient_id, need_oz)
    SELECT v.material_id,
           ROUND(SUM(v.material_contribution_oz) * p_produced_units, 6)
    FROM v_product_bom_flat v
    WHERE v.product_id = p_product_id
      AND v.plan_id = p_plan_id
    GROUP BY v.material_id;

    -- sufficiency check
    IF EXISTS (
      SELECT 1
      FROM _req r
      LEFT JOIN (
        SELECT ingredient_id,
               SUM(quantity_on_hand_oz) AS on_hand_ok
        FROM INGREDIENT_BATCHES
        WHERE (expiration_date IS NULL OR expiration_date >= CURDATE())
        GROUP BY ingredient_id
      ) s ON s.ingredient_id = r.ingredient_id
      WHERE COALESCE(s.on_hand_ok,0) < r.need_oz
    ) THEN
      ROLLBACK;
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='Insufficient quantity for one or more ingredients (FEFO).';
    END IF;

    DROP TEMPORARY TABLE IF EXISTS _alloc;
    CREATE TEMPORARY TABLE _alloc(
      ingredient_id INT,
      ingredient_batch_id VARCHAR(150),
      alloc_oz DECIMAL(18,4),
      unit_cost DECIMAL(18,6)
    ) ENGINE=MEMORY;

    DROP TEMPORARY TABLE IF EXISTS _lots;
    CREATE TEMPORARY TABLE _lots AS
    SELECT ib.ingredient_id,
           ib.lot_number,
           ib.quantity_on_hand_oz AS rem_on_hand,
           ib.unit_cost_per_oz AS unit_cost,
           ib.expiration_date,
           ib.received_date
    FROM INGREDIENT_BATCHES ib
    JOIN _req r ON r.ingredient_id = ib.ingredient_id
    WHERE (ib.expiration_date IS NULL OR ib.expiration_date >= CURDATE());

    CREATE INDEX fefo_idx ON _lots(ingredient_id, expiration_date, received_date, lot_number);

    alloc_loop: WHILE EXISTS(SELECT 1 FROM _req WHERE need_oz > 0) DO
      DROP TEMPORARY TABLE IF EXISTS _next;
      CREATE TEMPORARY TABLE _next AS
      SELECT l.ingredient_id, l.lot_number, l.rem_on_hand, l.unit_cost
      FROM _lots l
      JOIN _req r ON r.ingredient_id = l.ingredient_id AND r.need_oz > 0
      WHERE l.rem_on_hand > 0
      ORDER BY l.expiration_date IS NULL,
               l.expiration_date,
               l.received_date,
               l.lot_number
      LIMIT 1;

      IF (SELECT COUNT(*) FROM _next) = 0 THEN
        SET v_missing = 1;
        LEAVE alloc_loop;
      END IF;

      SET @nid  := (SELECT ingredient_id FROM _next LIMIT 1);
      SET @lot  := (SELECT lot_number    FROM _next LIMIT 1);
      SET @onh  := (SELECT rem_on_hand   FROM _next LIMIT 1);
      SET @uc   := (SELECT unit_cost     FROM _next LIMIT 1);
      SET @need := (SELECT need_oz FROM _req WHERE ingredient_id = @nid);

      SET @alloc := IF(@need < @onh, @need, @onh);

      INSERT INTO _alloc(ingredient_id, ingredient_batch_id, alloc_oz, unit_cost)
      VALUES(@nid, @lot, @alloc, @uc);

      UPDATE _req
      SET need_oz = need_oz - @alloc
      WHERE ingredient_id = @nid;

      UPDATE _lots
      SET rem_on_hand = rem_on_hand - @alloc
      WHERE lot_number = @lot;
    END WHILE;

    IF v_missing = 1 THEN
      ROLLBACK;
      SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT='Unexpected FEFO allocation failure.';
    END IF;

    INSERT INTO BATCH_CONSUMPTION(
      product_batch_id, ingredient_batch_id,
      quantity_consumed_oz, unit_cost_snapshot,
      extended_cost_snapshot, consumption_date
    )
    SELECT v_product_lot,
           a.ingredient_batch_id,
           a.alloc_oz,
           a.unit_cost,
           ROUND(a.alloc_oz * a.unit_cost, 4),
           CURDATE()
    FROM _alloc a;
  END IF;

  SELECT COALESCE(SUM(extended_cost_snapshot),0)
    INTO v_total_cost
  FROM BATCH_CONSUMPTION
  WHERE product_batch_id = v_product_lot;

  UPDATE PRODUCT_BATCHES
  SET total_cost = v_total_cost,
      cost_per_unit = ROUND(v_total_cost / p_produced_units, 6)
  WHERE lot_number = v_product_lot;

  COMMIT;

  SELECT v_product_lot AS product_lot_number,
         v_total_cost AS total_cost,
         ROUND(v_total_cost / p_produced_units, 6) AS cost_per_unit;
END $$

DROP PROCEDURE IF EXISTS q_batch_cost_summary $$
CREATE PROCEDURE q_batch_cost_summary(
  IN p_product_lot_number VARCHAR(150)
)
BEGIN
  SELECT pb.total_cost,
         pb.quantity_produced_units AS produced_units,
         pb.cost_per_unit
  FROM PRODUCT_BATCHES pb
  WHERE pb.lot_number = p_product_lot_number;
END $$

------------------------------------------------------------
-- 8) TRACEABILITY & INVENTORY REPORTS
------------------------------------------------------------

DROP PROCEDURE IF EXISTS sp_traceability $$
CREATE PROCEDURE sp_traceability(
  IN p_ingredient_id INT,
  IN p_ingredient_lot_number VARCHAR(150),
  IN p_start_date DATE,
  IN p_end_date DATE
)
BEGIN
  SELECT DISTINCT pb.lot_number AS product_lot_number,
         pb.product_id,
         p.product_name,
         pb.manufacturer_id,
         pb.production_date
  FROM PRODUCT_BATCHES pb
  JOIN BATCH_CONSUMPTION bc ON bc.product_batch_id = pb.lot_number
  JOIN INGREDIENT_BATCHES ib ON ib.lot_number = bc.ingredient_batch_id
  JOIN PRODUCTS p ON p.product_id = pb.product_id
  WHERE (p_ingredient_lot_number IS NOT NULL AND ib.lot_number = p_ingredient_lot_number
         OR (p_ingredient_lot_number IS NULL
             AND p_ingredient_id IS NOT NULL
             AND ib.ingredient_id = p_ingredient_id))
    AND (p_start_date IS NULL OR pb.production_date >= p_start_date)
    AND (p_end_date   IS NULL OR pb.production_date <= p_end_date)
  ORDER BY pb.production_date DESC;
END $$

DROP PROCEDURE IF EXISTS q_onhand_by_item_or_lot $$
CREATE PROCEDURE q_onhand_by_item_or_lot(
  IN p_ingredient_id INT
)
BEGIN
  -- per lot
  SELECT 'LOT' AS key_type,
         ib.lot_number AS ingredient_or_lot,
         i.ingredient_name,
         ib.quantity_on_hand_oz,
         ib.expiration_date
  FROM INGREDIENT_BATCHES ib
  JOIN INGREDIENTS i ON i.ingredient_id = ib.ingredient_id
  WHERE (p_ingredient_id IS NULL OR ib.ingredient_id = p_ingredient_id)

  UNION ALL

  -- per item total
  SELECT 'ITEM' AS key_type,
         CAST(i.ingredient_id AS CHAR(50)) AS ingredient_or_lot,
         i.ingredient_name,
         SUM(ib.quantity_on_hand_oz) AS quantity_on_hand_oz,
         NULL AS expiration_date
  FROM INGREDIENT_BATCHES ib
  JOIN INGREDIENTS i ON i.ingredient_id = ib.ingredient_id
  WHERE (p_ingredient_id IS NULL OR ib.ingredient_id = p_ingredient_id)
  GROUP BY i.ingredient_id, i.ingredient_name;
END $$

DROP PROCEDURE IF EXISTS q_nearly_out_of_stock $$
CREATE PROCEDURE q_nearly_out_of_stock(IN p_manufacturer_id INT)
BEGIN
  SELECT i.ingredient_id,
         i.ingredient_name,
         o.qty_on_hand_oz,
         t.threshold_units
  FROM (
    SELECT ri.ingredient_id,
           MIN(p.standard_batch_units) AS threshold_units
    FROM RECIPE_PLANS rp
    JOIN RECIPE_INGREDIENTS ri ON ri.plan_id = rp.plan_id
    JOIN PRODUCTS p ON p.product_id = rp.product_id
    WHERE rp.manufacturer_id = p_manufacturer_id
    GROUP BY ri.ingredient_id
  ) AS t
  JOIN (
    SELECT ingredient_id,
           SUM(quantity_on_hand_oz) AS qty_on_hand_oz
    FROM INGREDIENT_BATCHES
    GROUP BY ingredient_id
  ) AS o ON o.ingredient_id = t.ingredient_id
  JOIN INGREDIENTS i ON i.ingredient_id = t.ingredient_id
  WHERE o.qty_on_hand_oz < t.threshold_units
  ORDER BY i.ingredient_name;
END $$

DROP PROCEDURE IF EXISTS q_almost_expired_lots $$
CREATE PROCEDURE q_almost_expired_lots(
  IN p_window_days INT
)
BEGIN
  SELECT ib.lot_number,
         i.ingredient_name,
         ib.expiration_date,
         DATEDIFF(ib.expiration_date, CURDATE()) AS days_left
  FROM INGREDIENT_BATCHES ib
  JOIN INGREDIENTS i ON i.ingredient_id = ib.ingredient_id
  WHERE ib.expiration_date IS NOT NULL
    AND DATEDIFF(ib.expiration_date, CURDATE()) BETWEEN 0 AND COALESCE(p_window_days, 10)
  ORDER BY days_left ASC, i.ingredient_name;
END $$

------------------------------------------------------------
-- 9) VIEWER — BROWSE / PRODUCT / COMPARE
------------------------------------------------------------

DROP PROCEDURE IF EXISTS q_browse_products $$
CREATE PROCEDURE q_browse_products()
BEGIN
  SELECT * FROM v_browse_products
  ORDER BY manufacturer_name, category_name, product_name;
END $$

DROP PROCEDURE IF EXISTS q_product_with_ingredients $$
CREATE PROCEDURE q_product_with_ingredients(IN p_product_id INT)
BEGIN
  SELECT p.product_name,
         i.ingredient_name AS ingredient_name,
         NULL AS child_ingredient,
         ri.quantity_required_oz AS required_qty
  FROM PRODUCTS p
  JOIN RECIPE_PLANS rp ON p.product_id = rp.product_id
  JOIN RECIPE_INGREDIENTS ri ON rp.plan_id = ri.plan_id
  JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
  WHERE p.product_id = p_product_id
    AND rp.is_active = TRUE

  UNION ALL

  SELECT p.product_name,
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
         ) AS required_qty
  FROM PRODUCTS p
  JOIN RECIPE_PLANS rp ON p.product_id = rp.product_id
  JOIN RECIPE_INGREDIENTS ri ON rp.plan_id = ri.plan_id
  JOIN INGREDIENTS i ON ri.ingredient_id = i.ingredient_id
  JOIN INGREDIENT_COMPOSITION ic ON i.ingredient_id = ic.parent_ingredient_id
  JOIN INGREDIENTS ci ON ic.child_ingredient_id = ci.ingredient_id
  WHERE p.product_id = p_product_id
    AND rp.is_active = TRUE
  ORDER BY 4 DESC, 1, 2, 3;
END $$

DROP PROCEDURE IF EXISTS q_compare_products_for_dnc $$
CREATE PROCEDURE q_compare_products_for_dnc(
  IN p_product_id_A INT,
  IN p_plan_id_A INT,
  IN p_product_id_B INT,
  IN p_plan_id_B INT
)
BEGIN
  SELECT i1.ingredient_name AS offending_a,
         i2.ingredient_name AS offending_b
  FROM DO_NOT_COMBINE d
  JOIN (
    SELECT DISTINCT material_id
    FROM v_product_bom_flat
    WHERE product_id = p_product_id_A AND plan_id = p_plan_id_A
  ) AS A ON A.material_id = d.ingredient_id_a
  JOIN (
    SELECT DISTINCT material_id
    FROM v_product_bom_flat
    WHERE product_id = p_product_id_B AND plan_id = p_plan_id_B
  ) AS B ON B.material_id = d.ingredient_id_b
  JOIN INGREDIENTS i1 ON i1.ingredient_id = d.ingredient_id_a
  JOIN INGREDIENTS i2 ON i2.ingredient_id = d.ingredient_id_b;
END $$

------------------------------------------------------------
-- 10) TRIGGERS
------------------------------------------------------------

-- Ingredient batch insert: set defaults, validate lot
DROP TRIGGER IF EXISTS trg_set_lot_number $$
CREATE TRIGGER trg_set_lot_number
BEFORE INSERT ON INGREDIENT_BATCHES
FOR EACH ROW
BEGIN
  -- Default received_date to today if not provided
  IF NEW.received_date IS NULL THEN
    SET NEW.received_date = CURDATE();
  END IF;

  -- Auto-generate lot number if not given
  IF NEW.lot_number IS NULL OR NEW.lot_number = '' THEN
    SET NEW.lot_number = fn_make_ingredient_lot_number(
                           NEW.ingredient_id,
                           NEW.supplier_id,
                           NEW.ingredient_batch_id
                         );
  END IF;

  -- Validate pattern like 101-20-B0001
  -- Validate pattern like 101-20-B0001 (B followed by 4 digits)
  IF NOT (NEW.lot_number REGEXP CONCAT('^', NEW.ingredient_id, '-', NEW.supplier_id, '-B[0-9]{4}$')) THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Invalid lot number format: expected <ingredientId>-<supplierId>-Bxxxx';
  END IF;

  -- Enforce uniqueness of lot_number (reject duplicates)
  IF (SELECT COUNT(*) FROM INGREDIENT_BATCHES WHERE lot_number = NEW.lot_number) > 0 THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT = 'Duplicate lot number';
  END IF;

  -- Default on-hand = received if null
  IF NEW.quantity_on_hand_oz IS NULL THEN
    SET NEW.quantity_on_hand_oz = NEW.quantity_received_oz;
  END IF;
END $$

-- Consumption trigger: prevent expired & enforce 90-day remaining shelf life
DROP TRIGGER IF EXISTS trg_prevent_expired_consumption $$
CREATE TRIGGER trg_prevent_expired_consumption
BEFORE INSERT ON BATCH_CONSUMPTION
FOR EACH ROW
BEGIN
  DECLARE v_exp DATE;

  -- Default consumption_date to today if not provided
  IF NEW.consumption_date IS NULL THEN
    SET NEW.consumption_date = CURDATE();
  END IF;

  -- Look up ingredient batch expiration
  SELECT expiration_date
    INTO v_exp
  FROM INGREDIENT_BATCHES
  WHERE lot_number = NEW.ingredient_batch_id
  LIMIT 1;

  IF v_exp IS NULL THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT='Invalid ingredient batch lot — not found.';
  END IF;

  -- 1) Hard stop if already expired at consumption
  IF v_exp < NEW.consumption_date THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT='Cannot consume ingredient — selected batch is expired.';

  -- 2) 90-day rule: must have at least 90 days of shelf life left
  ELSEIF v_exp < NEW.consumption_date + INTERVAL 90 DAY THEN
    SIGNAL SQLSTATE '45000'
      SET MESSAGE_TEXT='Cannot consume ingredient — less than 90 days of shelf life remain for this batch.';
  END IF;
END $$

-- Keep receipt trigger (on-hand default) for safety
DROP TRIGGER IF EXISTS trg_onhand_after_receipt $$
CREATE TRIGGER trg_onhand_after_receipt
BEFORE INSERT ON INGREDIENT_BATCHES
FOR EACH ROW
BEGIN
  IF NEW.quantity_on_hand_oz IS NULL THEN
    SET NEW.quantity_on_hand_oz = NEW.quantity_received_oz;
  END IF;
END $$

-- Decrement on-hand after consumption
DROP TRIGGER IF EXISTS trg_onhand_after_consumption $$
CREATE TRIGGER trg_onhand_after_consumption
AFTER INSERT ON BATCH_CONSUMPTION
FOR EACH ROW
BEGIN
  UPDATE INGREDIENT_BATCHES
  SET quantity_on_hand_oz = quantity_on_hand_oz - NEW.quantity_consumed_oz
  WHERE lot_number = NEW.ingredient_batch_id;
END $$

-- Adjust on-hand if receipt qty changes (simple policy)
DROP TRIGGER IF EXISTS trg_onhand_adjustment $$
CREATE TRIGGER trg_onhand_adjustment
BEFORE UPDATE ON INGREDIENT_BATCHES
FOR EACH ROW
BEGIN
  IF NEW.quantity_received_oz <> OLD.quantity_received_oz THEN
    SET NEW.quantity_on_hand_oz = NEW.quantity_received_oz;
  END IF;
END $$

------------------------------------------------------------
-- 11) DONE WITH ROUTINES
------------------------------------------------------------

-- Ensure unique index on lot_number to enforce uniqueness at the schema level
ALTER TABLE INGREDIENT_BATCHES
  ADD UNIQUE INDEX ux_ingredient_batches_lot_number (lot_number) $$

DELIMITER ;
