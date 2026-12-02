-- STN API schema v9 (PostgreSQL).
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
DROP TRIGGER IF EXISTS identity_principals_no_delete ON identity_principals;
CREATE TRIGGER identity_principals_no_delete BEFORE DELETE ON identity_principals
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('identity principal records cannot be deleted');
DROP TRIGGER IF EXISTS identity_principals_identity_fixed ON identity_principals;
CREATE TRIGGER identity_principals_identity_fixed BEFORE UPDATE ON identity_principals
    FOR EACH ROW WHEN (NEW.application_subject IS DISTINCT FROM OLD.application_subject
        OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id OR NEW.object_id IS DISTINCT FROM OLD.object_id
        OR NEW.first_seen_at IS DISTINCT FROM OLD.first_seen_at)
    EXECUTE FUNCTION stn_reject_change('canonical identity facts are immutable');
DROP TRIGGER IF EXISTS identity_principal_events_no_change ON identity_principal_events;
CREATE TRIGGER identity_principal_events_no_change BEFORE UPDATE OR DELETE ON identity_principal_events
    FOR EACH ROW EXECUTE FUNCTION stn_reject_change('identity principal events are append-only');
