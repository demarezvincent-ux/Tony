-- ============================================
-- Tony — Technician Assistant Database Schema
-- ============================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA extensions;

-- 1. Clients table (shared access code authentication)
CREATE TABLE IF NOT EXISTS clients (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id TEXT NOT NULL UNIQUE,
    company_name TEXT,
    access_code TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Documents table (uploaded manuals/guides)
CREATE TABLE IF NOT EXISTS documents (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id TEXT NOT NULL REFERENCES clients(company_id),
    filename TEXT NOT NULL,
    title TEXT,
    author TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(company_id, filename)
);

-- 3. Document chunks (for vector search)
CREATE TABLE IF NOT EXISTS document_chunks (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}'::JSONB,
    embedding VECTOR(384),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Index for vector similarity search
CREATE INDEX IF NOT EXISTS idx_document_chunks_embedding
    ON document_chunks USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);

-- Index for metadata filtering
CREATE INDEX IF NOT EXISTS idx_document_chunks_metadata_company
    ON document_chunks USING GIN ((metadata->'company_id'));

CREATE INDEX IF NOT EXISTS idx_document_chunks_metadata_filename
    ON document_chunks USING GIN ((metadata->'filename'));

-- 4. Messages table (chat history)
CREATE TABLE IF NOT EXISTS messages (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    chat_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]'::JSONB,
    company_id TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_chat_id ON messages(chat_id);
CREATE INDEX IF NOT EXISTS idx_messages_company_id ON messages(company_id);

-- 5. Hybrid search RPC function
CREATE OR REPLACE FUNCTION match_documents_hybrid(
    query_embedding VECTOR(384),
    query_text TEXT DEFAULT '',
    match_threshold FLOAT DEFAULT 0.1,
    match_count INT DEFAULT 20,
    filter_company_id TEXT DEFAULT NULL,
    company_id_filter TEXT DEFAULT NULL,
    text_search_query TEXT DEFAULT ''
)
RETURNS TABLE (
    id UUID,
    content TEXT,
    metadata JSONB,
    similarity FLOAT
)
LANGUAGE plpgsql
AS $$
DECLARE
    effective_company_id TEXT;
    effective_fts TEXT;
BEGIN
    -- Handle both parameter naming conventions
    effective_company_id := COALESCE(filter_company_id, company_id_filter);
    effective_fts := COALESCE(NULLIF(text_search_query, ''), NULLIF(query_text, ''));

    RETURN QUERY
    SELECT
        dc.id,
        dc.content,
        dc.metadata,
        (1 - (dc.embedding <=> query_embedding))::FLOAT AS similarity
    FROM document_chunks dc
    WHERE
        (effective_company_id IS NULL OR dc.metadata->>'company_id' = effective_company_id)
        AND (dc.metadata->>'is_active' IS NULL OR dc.metadata->>'is_active' = 'true')
        AND (1 - (dc.embedding <=> query_embedding)) > match_threshold
    ORDER BY dc.embedding <=> query_embedding
    LIMIT match_count;
END;
$$;

-- 6. Enable RLS (Row Level Security)
ALTER TABLE clients ENABLE ROW LEVEL SECURITY;
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE document_chunks ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;

-- Public read access policies (API Key-based auth)
CREATE POLICY "Allow read access" ON clients FOR SELECT USING (true);
CREATE POLICY "Allow all access" ON documents FOR ALL USING (true);
CREATE POLICY "Allow all access" ON document_chunks FOR ALL USING (true);
CREATE POLICY "Allow all access" ON messages FOR ALL USING (true);

-- 7. Storage bucket for document files
-- Run in Supabase dashboard: Create a bucket named "documents" with public access disabled

-- 8. Seed a test client (Optional - update with your own)
-- INSERT INTO clients (company_id, company_name, access_code) VALUES ('demo-company', 'Demo Workshop', 'demo1234');
