-- STN API schema v11 (SQLite).
-- Adverse registration findings (directive section 8): an admin who is not the clinician records
-- that a public-register check found the registration suspended or cancelled, or could not be
-- verified. A finding is evidence of a check, not a decision about the clinician; it removes
-- clinical access until a later attestation of a current registration. Append-only.
CREATE TABLE IF NOT EXISTS registration_findings (
    id               TEXT PRIMARY KEY,
    org_id           TEXT NOT NULL,
    registration_id  TEXT NOT NULL,
    subject          TEXT NOT NULL,
    outcome          TEXT NOT NULL CHECK (outcome IN ('suspended', 'cancelled', 'unable_to_verify')),
    source_url       TEXT NOT NULL,
    checked_on       TEXT NOT NULL,
    recorded_by      TEXT NOT NULL,
    recorded_at      TEXT NOT NULL,
    CHECK (recorded_by <> subject)
);
CREATE INDEX IF NOT EXISTS registration_findings_reg_idx ON registration_findings (org_id, registration_id, recorded_at);
CREATE TRIGGER IF NOT EXISTS registration_findings_no_update BEFORE UPDATE ON registration_findings
BEGIN SELECT RAISE(ABORT, 'registration findings are append-only'); END;
CREATE TRIGGER IF NOT EXISTS registration_findings_no_delete BEFORE DELETE ON registration_findings
BEGIN SELECT RAISE(ABORT, 'registration findings are append-only'); END;
