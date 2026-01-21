-- 1. Enable Vector Extension for AI Embeddings
CREATE EXTENSION IF NOT EXISTS vector;

-- 2. Items Table
-- Stores metadata and the 384-dimensional vector for semantic search
CREATE TABLE items (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    category VARCHAR(100),
    description TEXT,
    image_url TEXT,
    
    -- Location Data
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location_label VARCHAR(255), -- e.g. "Library", "Gym"
    
    -- Metadata
    found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    reported_by VARCHAR(255),
    
    -- Status
    is_approved BOOLEAN DEFAULT FALSE,
    is_returned BOOLEAN DEFAULT FALSE,
    
    -- AI Brain
    embedding vector(384) -- Matches Sentence-Transformers output
);

-- 3. Claims Table
-- Tracks who is trying to get their stuff back
CREATE TABLE claims (
    id SERIAL PRIMARY KEY,
    item_id INTEGER REFERENCES items(id),
    student_id VARCHAR(50),
    student_email VARCHAR(255),
    claim_description TEXT, -- "It has a scratch on the left side"
    status VARCHAR(20) DEFAULT 'pending', -- pending, approved, rejected
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 4. Admins Table
CREATE TABLE admins (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'moderator'
);

-- 5. Indexes for Speed
-- IVFFlat index allows for super-fast approximate nearest neighbor search
CREATE INDEX ON items USING ivfflat (embedding vector_cosine_ops)
    WITH (lists = 100);
