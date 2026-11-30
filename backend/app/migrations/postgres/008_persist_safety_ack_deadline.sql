-- Persist the acknowledgement deadline calculated when the escalation is opened.
-- Existing records are backfilled using the documented engineering defaults; historical
-- runtime environment values cannot be reconstructed. This migration does not approve them.
ALTER TABLE safety_escalations ADD COLUMN IF NOT EXISTS acknowledge_by TEXT;
UPDATE safety_escalations
SET acknowledge_by = (opened_at::timestamptz +
    CASE severity
        WHEN 'immediate_emergency' THEN INTERVAL '5 minutes'
        WHEN 'urgent_assessment' THEN INTERVAL '60 minutes'
        WHEN 'increased_concern' THEN INTERVAL '1440 minutes'
        WHEN 'routine_monitoring' THEN INTERVAL '10080 minutes'
    END)::text
WHERE acknowledge_by IS NULL;

-- The deadline is an opening fact. Protect it with the same database-level
-- immutability rule as severity and opened_at.
DROP TRIGGER IF EXISTS safety_escalations_opening_fixed ON safety_escalations;
CREATE TRIGGER safety_escalations_opening_fixed BEFORE UPDATE ON safety_escalations
    FOR EACH ROW WHEN (OLD.status = 'resolved'
        OR NEW.id IS DISTINCT FROM OLD.id OR NEW.org_id IS DISTINCT FROM OLD.org_id
        OR NEW.client_id IS DISTINCT FROM OLD.client_id OR NEW.assessment_id IS DISTINCT FROM OLD.assessment_id
        OR NEW.source IS DISTINCT FROM OLD.source OR NEW.severity IS DISTINCT FROM OLD.severity
        OR NEW.opened_by IS DISTINCT FROM OLD.opened_by OR NEW.opened_at IS DISTINCT FROM OLD.opened_at
        OR NEW.acknowledge_by IS DISTINCT FROM OLD.acknowledge_by)
    EXECUTE FUNCTION stn_reject_change('safety escalation opening facts and acknowledgement deadline are fixed');
