-- Trigger: compute lot_number on insert and enforce pattern + uniqueness
-- This trigger sets NEW.lot_number = CONCAT(ingredient_id, '-', supplier_id, '-', ingredient_batch_id)
-- if it's not provided, validates that it matches <ingredientId>-<supplierId>-Bxxxx and rejects duplicates.

CREATE TRIGGER trg_compute_ingredient_lot_number
BEFORE INSERT ON INGREDIENT_BATCHES
FOR EACH ROW
BEGIN
    -- If caller didn't set lot_number, compute it from ids
    IF NEW.lot_number IS NULL OR NEW.lot_number = '' THEN
        SET NEW.lot_number = CONCAT(NEW.ingredient_id, '-', NEW.supplier_id, '-', NEW.ingredient_batch_id);
    END IF;

    -- Validate pattern: <ingredientId>-<supplierId>-Bdddd (B followed by 4 digits)
    -- Build a regex anchored to the computed ingredient/supplier ids for extra safety
    SET @pattern = CONCAT('^', NEW.ingredient_id, '-', NEW.supplier_id, '-B[0-9]{4}$');
    IF NOT (NEW.lot_number REGEXP @pattern) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid lot_number pattern. Expect <ingredientId>-<supplierId>-Bxxxx';
    END IF;

    -- Enforce uniqueness by checking existing rows
    IF (SELECT COUNT(*) FROM INGREDIENT_BATCHES WHERE lot_number = NEW.lot_number) > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Duplicate lot_number';
    END IF;
END;
