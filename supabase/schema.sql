-- supabase/schema.sql
-- Run this in your Supabase SQL editor (Dashboard → SQL Editor → New query)

-- Enable pgcrypto for gen_random_uuid() if not already enabled
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ── notion_documents ─────────────────────────────────────────────────────────
-- Stores Notion pages fetched via the integration.
-- Designed for multi-user support and future AI/search features.

CREATE TABLE IF NOT EXISTS notion_documents (
    id               UUID        PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id          TEXT,                          -- Django user ID (for future RLS)
    connection_id    TEXT        NOT NULL,           -- Nango connection_id
    notion_page_id   TEXT        NOT NULL,           -- Notion page UUID
    title            TEXT,                          -- Extracted page title
    content          JSONB,                         -- Full raw Notion page object
    created_at       TIMESTAMPTZ DEFAULT NOW(),
    updated_at       TIMESTAMPTZ DEFAULT NOW(),

    -- Prevent duplicate pages per connection
    UNIQUE(connection_id, notion_page_id)
);

-- Index for fast lookup by connection
CREATE INDEX IF NOT EXISTS idx_notion_docs_connection
    ON notion_documents(connection_id);

-- Index for user-level queries (future multi-user support)
CREATE INDEX IF NOT EXISTS idx_notion_docs_user
    ON notion_documents(user_id);

-- Index for full-text search on title (future search feature)
CREATE INDEX IF NOT EXISTS idx_notion_docs_title
    ON notion_documents USING gin(to_tsvector('english', COALESCE(title, '')));

-- Auto-update updated_at on row update
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER notion_documents_updated_at
    BEFORE UPDATE ON notion_documents
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
