
------------------------------------------------------------
-- SAMPLE DATA (with FK-safe truncates)
------------------------------------------------------------

SET FOREIGN_KEY_CHECKS = 0;

TRUNCATE TABLE BATCH_CONSUMPTION;
TRUNCATE TABLE PRODUCT_BATCHES;
TRUNCATE TABLE INGREDIENT_BATCHES;
TRUNCATE TABLE SUPPLIER_FORMULATION_MATERIALS;
TRUNCATE TABLE SUPPLIER_FORMULATIONS;
TRUNCATE TABLE RECIPE_INGREDIENTS;
TRUNCATE TABLE RECIPE_PLANS;
TRUNCATE TABLE PRODUCTS;
TRUNCATE TABLE INGREDIENT_COMPOSITION;
TRUNCATE TABLE INGREDIENTS;
TRUNCATE TABLE CATEGORIES;
TRUNCATE TABLE MANUFACTURERS;
TRUNCATE TABLE SUPPLIERS;
TRUNCATE TABLE USERS;
TRUNCATE TABLE DO_NOT_COMBINE;

SET FOREIGN_KEY_CHECKS = 1;

-- USERS (enum values must match table: 'Manufacturer'|'Supplier'|'Viewer')
INSERT INTO USERS (user_id,username,first_name,last_name,role_code,password) VALUES
 ('MFG001','jsmith','John','Smith','Manufacturer','jsmith123'),
 ('MFG002','alee','Alice','Alice','Manufacturer','alee123'),
 ('SUP020','jdoe','Jane','Doe','Supplier','jdoe123'),
 ('SUP021','jmiller','James','Miller','Supplier','jmiller123'),
 ('VIEW001','bjohn','Bob','Johnson','Viewer','bjohn123');

-- SUPPLIERS
INSERT INTO SUPPLIERS (supplier_id, supplier_name, user_id) VALUES
 (20, 'Jane Doe', 'SUP020'),
 (21, 'James Miller', 'SUP021');

-- MANUFACTURERS
INSERT INTO MANUFACTURERS (manufacturer_id, manufacturer_name, user_id) VALUES
 (1, 'John Smith', 'MFG001'),
 (2, 'Alice Alice', 'MFG002');

-- CATEGORIES
INSERT INTO CATEGORIES (category_id, category_name) VALUES
 (2, 'Dinners'),
 (3, 'Sides');

-- INGREDIENTS
INSERT INTO INGREDIENTS (ingredient_id, ingredient_name, type) VALUES
 (101, 'Salt', 'ATOMIC'),
 (102, 'Pepper', 'ATOMIC'),
 (104, 'Sodium Phosphate', 'ATOMIC'),
 (106, 'Beef Steak', 'ATOMIC'),
 (108, 'Pasta', 'ATOMIC'),
 (109, 'Onion', 'ATOMIC'),
 (110, 'Tomato', 'ATOMIC'),
 (201, 'Seasoning Blend', 'COMPOUND'),
 (301, 'Super Seasoning', 'COMPOUND');

-- PRODUCTS
INSERT INTO PRODUCTS (product_id,product_number,product_name,category_id,manufacturer_id,standard_batch_units) VALUES
 (100,'P-100','Steak Dinner',2,1,100),
 (101,'P-101','Mac & Cheese',3,2,300),
 (102,'P-102','Preserved Meat',2,1,50);

-- RECIPE PLANS
INSERT INTO RECIPE_PLANS (plan_id,manufacturer_id,product_id,version_number,created_date,is_active) VALUES
 (1,1,100,1,'2025-06-30',TRUE),
 (2,1,101,1,'2025-07-21',TRUE),
 (3,1,102,1,'2025-11-14',TRUE);

-- SUPPLIER FORMULATIONS
INSERT INTO SUPPLIER_FORMULATIONS (formulation_id,supplier_id,ingredient_id,version_no,pack_size_oz,price_per_pack,effective_start,effective_end,is_active) VALUES
 (1,20,201,'1',8.0,20.0,'2025-01-01','2025-12-31',TRUE);

-- Added atomic ingredient formulations so they appear in supplier UI
INSERT INTO SUPPLIER_FORMULATIONS (formulation_id,supplier_id,ingredient_id,version_no,pack_size_oz,price_per_pack,effective_start,effective_end,is_active) VALUES
 (2,20,109,'1',10.0,5.50,'2025-01-01','2025-12-31',TRUE),
 (3,20,110,'1',12.0,6.75,'2025-01-01','2025-12-31',TRUE);

-- SUPPLIER FORMULATION MATERIALS
INSERT INTO SUPPLIER_FORMULATION_MATERIALS (formulation_id,ingredient_id,quantity_oz) VALUES
 (1,101,1.0),
 (1,102,0.5);

-- INGREDIENT COMPOSITION
-- Seasoning Blend (201) is made from atomic ingredients
INSERT INTO INGREDIENT_COMPOSITION (parent_ingredient_id, child_ingredient_id, quantity_required_oz) VALUES
 (201,101,1.00),
 (201,102,0.50);

-- Super Seasoning (301) includes compound + atomic
INSERT INTO INGREDIENT_COMPOSITION (parent_ingredient_id, child_ingredient_id, quantity_required_oz) VALUES
 (301,104,0.25),
 (301,101,0.75),
 (301,102,0.50);

-- RECIPE INGREDIENTS
INSERT INTO RECIPE_INGREDIENTS (plan_id,ingredient_id,quantity_required_oz) VALUES
 (1,106,6.0),
 (1,201,0.2),
 (1,108,7.0),
 (2,101,0.5),
 (2,102,2.0),
 (3,106,8.0),
 (3,104,0.3),
 (3,101,0.1);

-- INGREDIENT BATCHES
-- note: some expiration dates extended into 2026 to satisfy 90-day consumption rule
-- INGREDIENT BATCHES
INSERT INTO INGREDIENT_BATCHES (
  ingredient_batch_id,ingredient_id,supplier_id,owner_manufacturer_id,
  lot_number,quantity_received_oz,quantity_on_hand_oz,
  unit_cost_per_oz,formulation_id,received_date,expiration_date
) VALUES
 ('B0001',101,20,1,'101-20-B0001',1000,800,0.10,1,'2025-09-10','2025-11-15'),
 ('B0001',101,21,1,'101-21-B0001', 800,600,0.08,1,'2025-08-14','2025-10-30'),
 ('B0002',101,20,1,'101-20-B0002', 500,200,0.10,1,'2025-08-10','2025-11-01'),
 -- unchanged
 ('B0003',101,20,1,'101-20-B0003', 500,250,0.10,1,'2025-10-02','2026-02-01'),
 -- unchanged
 ('B0001',102,20,1,'102-20-B0001',1200,800,0.30,1,'2025-09-07','2026-02-01'),
 ('B0005',106,20,1,'106-20-B0005',3000,1548,0.50,1,'2025-10-10','2025-12-15'),
 -- CHANGED: initial qty so that 900 - 600 = 300 on hand after consumption
 ('B0006',106,20,1,'106-20-B0006', 900,900,0.50,1,'2025-07-10','2026-02-01'),
 ('B0001',108,20,1,'108-20-B0001',1000,600,0.25,1,'2025-08-13','2025-09-28'),
 -- unchanged
 ('B0003',108,20,1,'108-20-B0003',6300,5000,0.25,1,'2025-10-24','2026-02-01'),
 ('B0001',201,20,1,'201-20-B0001', 100, 88,2.50,1,'2025-08-21','2025-11-30'),
 -- CHANGED: initial qty so that 38 - 20 = 18 on hand after consumption
 ('B0002',201,20,1,'201-20-B0002',  38, 38,2.50,1,'2025-10-17','2026-02-15');

-- PRODUCT BATCHES
INSERT INTO PRODUCT_BATCHES (
  product_batch_id,product_id,manufacturer_id,plan_id,
  lot_number,quantity_produced_units,total_cost,cost_per_unit,
  production_date,expiration_date
) VALUES
 ('B0901',100,1,1,'100-MFG001-B0901',100,500,5,'2025-09-26','2025-11-15'),
 ('B0101',101,1,2,'101-MFG002-B0101',300,600,14,'2025-09-10','2025-10-30');

-- BATCH CONSUMPTION
-- All rows now satisfy: ingredient_expiration >= consumption_date + 90 days
INSERT INTO BATCH_CONSUMPTION (
  product_batch_id,ingredient_batch_id,
  quantity_consumed_oz,unit_cost_snapshot,extended_cost_snapshot,consumption_date
) VALUES
 ('100-MFG001-B0901','106-20-B0006',600,0.6, 6.0,'2025-10-30'),
 ('100-MFG001-B0901','201-20-B0002', 20,0.4, 8.0,'2025-11-04'),
 ('101-MFG002-B0101','101-20-B0003',150,1.4, 8.0,'2025-10-28'),
 ('101-MFG002-B0101','108-20-B0003',2100,1.9,22.0,'2025-10-28'),
 ('101-MFG002-B0101','102-20-B0001', 600,0.3, 7.0,'2025-10-28');

-- DO NOT COMBINE
-- Beef Steak (106) cannot be combined with Sodium Phosphate (104) - already in Steak Dinner
-- Salt (101) cannot be combined with Sodium Phosphate (104) - will create conflict for products using both
INSERT INTO DO_NOT_COMBINE (ingredient_id_a,ingredient_id_b,created_date) VALUES
(104,106,'2025-10-21'),
(101,104,'2025-11-14');
