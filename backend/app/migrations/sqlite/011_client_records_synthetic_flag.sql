-- Server-controlled synthetic UAT marker for client records (PR #108).
-- Set only by POST /v1/clients/synthetic-uat; never from a client-supplied payload.
-- INTEGER 0/1 boolean, matching the convention in migration 006, for PostgreSQL parity.
-- Existing records are real (or untagged) records and default to 0.
ALTER TABLE client_records ADD COLUMN is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1));

-- The marker is a creation fact: a synthetic record can never become real, or the reverse.
DROP TRIGGER IF EXISTS client_records_synthetic_fixed;
CREATE TRIGGER client_records_synthetic_fixed BEFORE UPDATE ON client_records
WHEN NEW.is_synthetic IS NOT OLD.is_synthetic
BEGIN SELECT RAISE(ABORT, 'the synthetic marker of a client record is fixed at creation'); END;
