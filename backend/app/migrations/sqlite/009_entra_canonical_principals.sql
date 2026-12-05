-- STN API schema v9 (SQLite).
-- Canonical Entra identity keys are tenant/object based; provider pairwise sub is retained separately.
CREATE TABLE IF NOT EXISTS identity_principals (
    application_subject TEXT PRIMARY KEY,
    tenant_id           TEXT NOT NULL,
    object_id           TEXT NOT NULL,
    issuer              TEXT NOT NULL,
    token_sub           TEXT NOT NULL,
    first_seen_at       TEXT NOT NULL,
    last_seen_at        TEXT NOT NULL,
    token_sub_changed_at TEXT,
    UNIQUE (tenant_id, object_id),
    CHECK (application_subject = 'entra:' || tenant_id || ':' || object_id)
);
CREATE TABLE IF NOT EXISTS identity_principal_events (
    id                  TEXT PRIMARY KEY,
    application_subject TEXT NOT NULL REFERENCES identity_principals(application_subject),
    issuer              TEXT NOT NULL,
    previous_token_sub  TEXT NOT NULL,
    new_token_sub       TEXT NOT NULL,
    changed_at          TEXT NOT NULL,
    CHECK (previous_token_sub <> new_token_sub)
);
CREATE INDEX IF NOT EXISTS identity_principals_tenant_idx ON identity_principals (tenant_id, object_id);
CREATE TRIGGER IF NOT EXISTS identity_principals_no_delete BEFORE DELETE ON identity_principals
BEGIN SELECT RAISE(ABORT, 'identity principal records cannot be deleted'); END;
CREATE TRIGGER IF NOT EXISTS identity_principals_identity_fixed BEFORE UPDATE ON identity_principals
WHEN NEW.application_subject IS NOT OLD.application_subject
    OR NEW.tenant_id IS NOT OLD.tenant_id OR NEW.object_id IS NOT OLD.object_id
    OR NEW.first_seen_at IS NOT OLD.first_seen_at
BEGIN SELECT RAISE(ABORT, 'canonical identity facts are immutable'); END;
CREATE TRIGGER IF NOT EXISTS identity_principal_events_no_update BEFORE UPDATE ON identity_principal_events
BEGIN SELECT RAISE(ABORT, 'identity principal events are append-only'); END;
CREATE TRIGGER IF NOT EXISTS identity_principal_events_no_delete BEFORE DELETE ON identity_principal_events
BEGIN SELECT RAISE(ABORT, 'identity principal events are append-only'); END;
