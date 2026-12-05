-- Server-controlled synthetic UAT marker for client records (PR #108).
-- Set only by POST /v1/clients/synthetic-uat; never from a client-supplied payload.
-- INTEGER 0/1 boolean, matching the convention in migration 006, for SQLite parity.
-- Existing records are real (or untagged) records and default to 0.
ALTER TABLE client_records ADD COLUMN IF NOT EXISTS is_synthetic INTEGER NOT NULL DEFAULT 0;
ALTER TABLE client_records DROP CONSTRAINT IF EXISTS client_records_is_synthetic_check;
ALTER TABLE client_records ADD CONSTRAINT client_records_is_synthetic_check CHECK (is_synthetic IN (0, 1));

-- The marker is a creation fact: a synthetic record can never become real, or the reverse.
DROP TRIGGER IF EXISTS client_records_synthetic_fixed ON client_records;
CREATE TRIGGER client_records_synthetic_fixed BEFORE UPDATE ON client_records
    FOR EACH ROW WHEN (NEW.is_synthetic IS DISTINCT FROM OLD.is_synthetic)
    EXECUTE FUNCTION stn_reject_change('the synthetic marker of a client record is fixed at creation');
