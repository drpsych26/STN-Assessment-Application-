-- Persist the acknowledgement deadline calculated when the escalation is opened.
-- Existing records are backfilled using the documented engineering defaults; historical
-- runtime environment values cannot be reconstructed. This migration does not approve them.
ALTER TABLE safety_escalations ADD COLUMN acknowledge_by TEXT;
UPDATE safety_escalations
SET acknowledge_by = datetime(opened_at,
    CASE severity
        WHEN 'immediate_emergency' THEN '+5 minutes'
        WHEN 'urgent_assessment' THEN '+60 minutes'
        WHEN 'increased_concern' THEN '+1440 minutes'
        WHEN 'routine_monitoring' THEN '+10080 minutes'
    END)
WHERE acknowledge_by IS NULL;

-- The deadline is an opening fact. Protect it with the same database-level
-- immutability rule as severity and opened_at.
DROP TRIGGER IF EXISTS safety_escalations_opening_fixed;
CREATE TRIGGER safety_escalations_opening_fixed BEFORE UPDATE ON safety_escalations
WHEN OLD.status = 'resolved'
    OR NEW.id IS NOT OLD.id OR NEW.org_id IS NOT OLD.org_id OR NEW.client_id IS NOT OLD.client_id
    OR NEW.assessment_id IS NOT OLD.assessment_id OR NEW.source IS NOT OLD.source
    OR NEW.severity IS NOT OLD.severity OR NEW.opened_by IS NOT OLD.opened_by
    OR NEW.opened_at IS NOT OLD.opened_at OR NEW.acknowledge_by IS NOT OLD.acknowledge_by
BEGIN SELECT RAISE(ABORT, 'safety escalation opening facts and acknowledgement deadline are fixed'); END;
