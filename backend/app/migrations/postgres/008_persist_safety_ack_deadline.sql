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
