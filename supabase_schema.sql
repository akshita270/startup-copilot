-- ============================================================
-- StartupAI — Supabase Schema
-- Run this in: Supabase Dashboard → SQL Editor → New Query
-- ============================================================

-- Runs table: stores each pipeline execution
CREATE TABLE IF NOT EXISTS runs (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  domain          TEXT NOT NULL,
  selected_idea   JSONB,
  agent_outputs   JSONB,
  status          TEXT NOT NULL DEFAULT 'completed',
  created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Auto-update updated_at on row change
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER runs_updated_at
  BEFORE UPDATE ON runs
  FOR EACH ROW
  EXECUTE FUNCTION update_updated_at_column();

-- Index for fast history queries
CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_runs_domain     ON runs(domain);

-- Row Level Security (optional — enable if you add auth later)
-- ALTER TABLE runs ENABLE ROW LEVEL SECURITY;

-- Allow the service role full access (used by backend)
-- The service key bypasses RLS by default, so no policies needed
-- for backend access.

-- If you want anon read access (for frontend direct queries):
-- CREATE POLICY "Allow anon read" ON runs
--   FOR SELECT USING (true);
