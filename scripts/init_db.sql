CREATE EXTENSION IF NOT EXISTS vector;

-- Articles ingested and scored
CREATE TABLE IF NOT EXISTS articles (
  id UUID PRIMARY KEY,
  source TEXT NOT NULL,
  url TEXT,
  title TEXT,
  body TEXT,
  language TEXT,
  country TEXT,
  published_at TIMESTAMPTZ,
  ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),

  -- risk scores (weak supervision)
  risk_env DOUBLE PRECISION,
  risk_social DOUBLE PRECISION,
  risk_reputation DOUBLE PRECISION,
  risk_integrity DOUBLE PRECISION,

  -- embeddings
  embedding vector(384)
);

-- Incident = cluster of related articles
CREATE TABLE IF NOT EXISTS incidents (
  id UUID PRIMARY KEY,
  country TEXT,
  risk_type TEXT, -- "env"|"social"|"reputation"|"integrity" or "mixed"
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),

  centroid vector(384)
);

-- Many-to-many link
CREATE TABLE IF NOT EXISTS incident_articles (
  incident_id UUID REFERENCES incidents(id) ON DELETE CASCADE,
  article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
  PRIMARY KEY (incident_id, article_id)
);

-- Alerts
CREATE TABLE IF NOT EXISTS alerts (
  id UUID PRIMARY KEY,
  incident_id UUID REFERENCES incidents(id) ON DELETE SET NULL,
  country TEXT,
  risk_type TEXT NOT NULL,
  severity DOUBLE PRECISION NOT NULL,
  confidence DOUBLE PRECISION NOT NULL,
  reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  status TEXT NOT NULL DEFAULT 'open' -- open|ack|closed
);

-- Evidence trail (audit)
CREATE TABLE IF NOT EXISTS alert_evidence (
  alert_id UUID REFERENCES alerts(id) ON DELETE CASCADE,
  article_id UUID REFERENCES articles(id) ON DELETE CASCADE,
  weight DOUBLE PRECISION NOT NULL DEFAULT 1.0,
  PRIMARY KEY (alert_id, article_id)
);

-- Useful indexes
CREATE INDEX IF NOT EXISTS idx_articles_country_time ON articles(country, published_at DESC);
CREATE INDEX IF NOT EXISTS idx_alerts_country_time ON alerts(country, created_at DESC);

-- pgvector indexes (tune later)
CREATE INDEX IF NOT EXISTS idx_articles_embedding_cosine ON articles
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_incidents_centroid_cosine ON incidents
USING ivfflat (centroid vector_cosine_ops) WITH (lists = 50);
