-- HIPC Rule 3A indirect health-information collection register (metadata only).
-- Source and action records are append-only; no clinical payloads are stored.
CREATE TABLE IF NOT EXISTS rule3a_collection_records (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    client_id TEXT NOT NULL REFERENCES client_records(id),
    source_type TEXT NOT NULL CHECK (source_type IN ('referral','clinician_third_party','imported_record','integration','other')),
    source_agency TEXT NOT NULL,
    collection_date TEXT NOT NULL,
    purpose TEXT NOT NULL,
    intended_recipients TEXT NOT NULL,
    collecting_agency_name TEXT NOT NULL,
    collecting_agency_address TEXT NOT NULL,
    holding_agency_name TEXT NOT NULL,
    holding_agency_address TEXT NOT NULL,
    law_authorised INTEGER NOT NULL CHECK (law_authorised IN (0, 1)),
    law_reference TEXT,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS rule3a_collection_org_idx ON rule3a_collection_records (org_id, collection_date);
CREATE INDEX IF NOT EXISTS rule3a_collection_client_idx ON rule3a_collection_records (org_id, client_id);
DROP TRIGGER IF EXISTS rule3a_collection_records_no_update ON rule3a_collection_records;
CREATE TRIGGER rule3a_collection_records_no_update BEFORE UPDATE ON rule3a_collection_records
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('Rule 3A collection records are append-only');
DROP TRIGGER IF EXISTS rule3a_collection_records_no_delete ON rule3a_collection_records;
CREATE TRIGGER rule3a_collection_records_no_delete BEFORE DELETE ON rule3a_collection_records
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('Rule 3A collection records are append-only');

CREATE TABLE IF NOT EXISTS rule3a_collection_actions (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    collection_id TEXT NOT NULL REFERENCES rule3a_collection_records(id),
    action_type TEXT NOT NULL CHECK (action_type IN ('notice_sent','exception_proposed','exception_decided')),
    action_date TEXT,
    method TEXT,
    evidence_ref TEXT,
    exception_code TEXT,
    rationale TEXT,
    related_action_id TEXT,
    decision TEXT CHECK (decision IN ('approved','rejected') OR decision IS NULL),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS rule3a_actions_collection_idx ON rule3a_collection_actions (org_id, collection_id, created_at);
DROP TRIGGER IF EXISTS rule3a_collection_actions_no_update ON rule3a_collection_actions;
CREATE TRIGGER rule3a_collection_actions_no_update BEFORE UPDATE ON rule3a_collection_actions
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('Rule 3A collection actions are append-only');
DROP TRIGGER IF EXISTS rule3a_collection_actions_no_delete ON rule3a_collection_actions;
CREATE TRIGGER rule3a_collection_actions_no_delete BEFORE DELETE ON rule3a_collection_actions
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('Rule 3A collection actions are append-only');
