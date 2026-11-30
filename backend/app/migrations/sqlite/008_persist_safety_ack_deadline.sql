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
