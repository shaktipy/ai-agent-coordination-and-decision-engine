-- ============================================================================
-- Supabase Schema for AI Agent Coordination Engine (Long-Term Memory & History)
-- Run this once in your Supabase Dashboard -> SQL Editor
-- ============================================================================

-- 1. Long-term memory & full review history per session (used by backend MemoryManager)
CREATE TABLE IF NOT EXISTS public.nexus_memory_sessions (
    session_id TEXT PRIMARY KEY,
    data JSONB NOT NULL DEFAULT '{}'::jsonb,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Optional: Enable RLS and allow authenticated / service access
ALTER TABLE public.nexus_memory_sessions ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Allow all access for nexus_memory_sessions" ON public.nexus_memory_sessions;
CREATE POLICY "Allow all access for nexus_memory_sessions"
    ON public.nexus_memory_sessions
    FOR ALL
    USING (true)
    WITH CHECK (true);

-- 2. Frontend Supabase sync tables (used by web/app.js)
CREATE TABLE IF NOT EXISTS public.nexus_reviews (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    code TEXT,
    query TEXT,
    overall_score INTEGER,
    executive_summary TEXT,
    full_report JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.nexus_reviews ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Allow all access for nexus_reviews" ON public.nexus_reviews;
CREATE POLICY "Allow all access for nexus_reviews"
    ON public.nexus_reviews
    FOR ALL
    USING (true)
    WITH CHECK (true);

CREATE TABLE IF NOT EXISTS public.nexus_learnings (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    note TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.nexus_learnings ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS "Allow all access for nexus_learnings" ON public.nexus_learnings;
CREATE POLICY "Allow all access for nexus_learnings"
    ON public.nexus_learnings
    FOR ALL
    USING (true)
    WITH CHECK (true);
