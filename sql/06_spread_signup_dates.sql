UPDATE customers
SET created_at = TIMESTAMP '2026-06-01'
               + random() * (TIMESTAMP '2026-10-31' - TIMESTAMP '2026-06-01');