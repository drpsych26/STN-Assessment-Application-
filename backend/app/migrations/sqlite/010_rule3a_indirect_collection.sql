-- HIPC Rule 3A indirect health-information collection register (metadata only).
-- No clinical payloads are stored. Free text that may identify the client or describe
-- their health (source agency, purpose, rationale) is held only as AES-GCM ciphertext
-- (app.crypto, associated data binds it to its row) so the disposal workflow can empty
-- it. Rows are otherwise fixed: only re-encryption (ciphertext) and disposal
-- (ciphertext emptied, disposed_at set) may change a row, and disposed rows are final.
CREATE TABLE IF NOT EXISTS rule3a_collection_records (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    client_id TEXT NOT NULL REFERENCES client_records(id),
    source_type TEXT NOT NULL CHECK (source_type IN ('referral','clinician_third_party','imported_record','integration','other')),
    detail_ciphertext BLOB NOT NULL,
    collection_date TEXT NOT NULL,
    intended_recipients TEXT NOT NULL,
    collecting_agency_name TEXT NOT NULL,
    collecting_agency_address TEXT NOT NULL,
    holding_agency_name TEXT NOT NULL,
    holding_agency_address TEXT NOT NULL,
    law_authorised INTEGER NOT NULL CHECK (law_authorised IN (0,1)),
    law_reference TEXT,
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    disposed_at TEXT
);
CREATE INDEX IF NOT EXISTS rule3a_collection_org_idx ON rule3a_collection_records (org_id, collection_date);
CREATE INDEX IF NOT EXISTS rule3a_collection_client_idx ON rule3a_collection_records (org_id, client_id);
CREATE TRIGGER IF NOT EXISTS rule3a_collection_records_no_update BEFORE UPDATE ON rule3a_collection_records
WHEN OLD.disposed_at IS NOT NULL
    OR NEW.id IS NOT OLD.id OR NEW.org_id IS NOT OLD.org_id OR NEW.client_id IS NOT OLD.client_id
    OR NEW.source_type IS NOT OLD.source_type OR NEW.collection_date IS NOT OLD.collection_date
    OR NEW.intended_recipients IS NOT OLD.intended_recipients
    OR NEW.collecting_agency_name IS NOT OLD.collecting_agency_name
    OR NEW.collecting_agency_address IS NOT OLD.collecting_agency_address
    OR NEW.holding_agency_name IS NOT OLD.holding_agency_name
    OR NEW.holding_agency_address IS NOT OLD.holding_agency_address
    OR NEW.law_authorised IS NOT OLD.law_authorised OR NEW.law_reference IS NOT OLD.law_reference
    OR NEW.created_by IS NOT OLD.created_by OR NEW.created_at IS NOT OLD.created_at
    OR (NEW.disposed_at IS NOT NULL AND length(NEW.detail_ciphertext) <> 0)
BEGIN SELECT RAISE(ABORT, 'Rule 3A collection records are append-only (re-encryption or disposal only)'); END;
CREATE TRIGGER IF NOT EXISTS rule3a_collection_records_no_delete BEFORE DELETE ON rule3a_collection_records
BEGIN SELECT RAISE(ABORT, 'Rule 3A collection records are append-only'); END;

CREATE TABLE IF NOT EXISTS rule3a_collection_actions (
    id TEXT PRIMARY KEY,
    org_id TEXT NOT NULL,
    collection_id TEXT NOT NULL REFERENCES rule3a_collection_records(id),
    action_type TEXT NOT NULL CHECK (action_type IN ('notice_sent','exception_proposed','exception_decided')),
    action_date TEXT,
    method TEXT,
    evidence_ref TEXT,
    exception_code TEXT,
    rationale_ciphertext BLOB,
    related_action_id TEXT,
    decision TEXT CHECK (decision IN ('approved','rejected') OR decision IS NULL),
    created_by TEXT NOT NULL,
    created_at TEXT NOT NULL,
    disposed_at TEXT
);
CREATE INDEX IF NOT EXISTS rule3a_actions_collection_idx ON rule3a_collection_actions (org_id, collection_id, created_at);
-- Workflow invariants enforced by the database as well as by the workflow checks in app.indirect_collection.
CREATE UNIQUE INDEX IF NOT EXISTS rule3a_actions_one_notice ON rule3a_collection_actions (collection_id)
    WHERE action_type = 'notice_sent';
CREATE UNIQUE INDEX IF NOT EXISTS rule3a_actions_one_decision ON rule3a_collection_actions (related_action_id)
    WHERE action_type = 'exception_decided';
CREATE UNIQUE INDEX IF NOT EXISTS rule3a_actions_one_approval ON rule3a_collection_actions (collection_id)
    WHERE action_type = 'exception_decided' AND decision = 'approved';
CREATE TRIGGER IF NOT EXISTS rule3a_collection_actions_no_update BEFORE UPDATE ON rule3a_collection_actions
WHEN OLD.disposed_at IS NOT NULL
    OR NEW.id IS NOT OLD.id OR NEW.org_id IS NOT OLD.org_id OR NEW.collection_id IS NOT OLD.collection_id
    OR NEW.action_type IS NOT OLD.action_type OR NEW.action_date IS NOT OLD.action_date
    OR NEW.method IS NOT OLD.method OR NEW.evidence_ref IS NOT OLD.evidence_ref
    OR NEW.exception_code IS NOT OLD.exception_code OR NEW.related_action_id IS NOT OLD.related_action_id
    OR NEW.decision IS NOT OLD.decision OR NEW.created_by IS NOT OLD.created_by
    OR NEW.created_at IS NOT OLD.created_at
    OR (OLD.rationale_ciphertext IS NULL AND NEW.rationale_ciphertext IS NOT NULL)
    OR (NEW.disposed_at IS NOT NULL AND length(NEW.rationale_ciphertext) <> 0)
BEGIN SELECT RAISE(ABORT, 'Rule 3A collection actions are append-only (re-encryption or disposal only)'); END;
CREATE TRIGGER IF NOT EXISTS rule3a_collection_actions_no_delete BEFORE DELETE ON rule3a_collection_actions
BEGIN SELECT RAISE(ABORT, 'Rule 3A collection actions are append-only'); END;
