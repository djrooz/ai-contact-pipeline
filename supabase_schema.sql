-- Run this in your Supabase SQL editor

CREATE TABLE IF NOT EXISTS briefs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ DEFAULT now(),
    filename TEXT,
    requirements JSONB,
    sup_list JSONB,
    status TEXT DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS companies_cache (
    domain TEXT PRIMARY KEY,
    name TEXT,
    industry_verdict TEXT,
    industry_confidence FLOAT,
    industry_reason TEXT,
    validated_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS contacts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brief_id UUID REFERENCES briefs(id) ON DELETE CASCADE,
    company_name TEXT,
    contact_name TEXT,
    title TEXT,
    email TEXT,
    linkedin_url TEXT,
    score INT,
    qualification JSONB,
    audit_card JSONB,
    include BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_contacts_brief_id ON contacts(brief_id);
CREATE INDEX IF NOT EXISTS idx_briefs_status ON briefs(status);
CREATE INDEX IF NOT EXISTS idx_cache_verdict ON companies_cache(industry_verdict);
