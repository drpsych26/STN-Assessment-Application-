-- Record which signed-off documentation closed an escalation: the assessment id is already
-- stored as documentation_ref; this adds the content hash of that assessment at resolution,
-- so later review can confirm exactly what was relied on. Hash only; no clinical content.
-- Resolved rows remain final under safety_escalations_opening_fixed (008).
ALTER TABLE safety_escalations ADD COLUMN IF NOT EXISTS documentation_hash TEXT;
