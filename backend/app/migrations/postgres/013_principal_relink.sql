-- STN API schema v10 (PostgreSQL).
-- Audited legacy-sub -> canonical Entra principal relink (operator CLI app.relink_principals).
-- principal_links maps each legacy provider subject to exactly one canonical entra:<tid>:<oid>
-- principal; principal_relink_runs is the completion marker that tid_oid mode requires before
-- it serves authenticated requests. Both are append-only.
CREATE TABLE IF NOT EXISTS principal_relink_runs (
    id               TEXT PRIMARY KEY,
    method           TEXT NOT NULL CHECK (method IN ('mapping', 'auto_no_legacy')),
    mapping_sha256   TEXT,
    linked_count     INTEGER NOT NULL DEFAULT 0,
    rows_updated     INTEGER NOT NULL DEFAULT 0,
    unmapped_count   INTEGER NOT NULL DEFAULT 0,
    operator         TEXT NOT NULL,
    completed_at     TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS principal_links (
    legacy_sub          TEXT PRIMARY KEY,
    application_subject TEXT NOT NULL UNIQUE,
    tenant_id           TEXT NOT NULL,
    object_id           TEXT NOT NULL,
    run_id              TEXT NOT NULL REFERENCES principal_relink_runs(id),
    linked_at           TEXT NOT NULL,
    CHECK (application_subject = 'entra:' || tenant_id || ':' || object_id),
    CHECK (legacy_sub <> application_subject)
);
DROP TRIGGER IF EXISTS principal_relink_runs_append_only ON principal_relink_runs;
CREATE TRIGGER principal_relink_runs_append_only BEFORE UPDATE OR DELETE ON principal_relink_runs
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('principal relink runs are append-only');
DROP TRIGGER IF EXISTS principal_links_append_only ON principal_links;
CREATE TRIGGER principal_links_append_only BEFORE UPDATE OR DELETE ON principal_links
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('principal links are append-only');
