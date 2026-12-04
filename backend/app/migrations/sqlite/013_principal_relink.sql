-- STN API schema v10 (SQLite).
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
CREATE TRIGGER IF NOT EXISTS principal_relink_runs_no_update BEFORE UPDATE ON principal_relink_runs
BEGIN SELECT RAISE(ABORT, 'principal relink runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS principal_relink_runs_no_delete BEFORE DELETE ON principal_relink_runs
BEGIN SELECT RAISE(ABORT, 'principal relink runs are append-only'); END;
CREATE TRIGGER IF NOT EXISTS principal_links_no_update BEFORE UPDATE ON principal_links
BEGIN SELECT RAISE(ABORT, 'principal links are append-only'); END;
CREATE TRIGGER IF NOT EXISTS principal_links_no_delete BEFORE DELETE ON principal_links
BEGIN SELECT RAISE(ABORT, 'principal links are append-only'); END;
