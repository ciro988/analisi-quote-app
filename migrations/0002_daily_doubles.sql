CREATE TABLE IF NOT EXISTS daily_doubles (
  id TEXT PRIMARY KEY,
  day TEXT NOT NULL UNIQUE,
  published_at TEXT NOT NULL,
  total_odds REAL NOT NULL,
  selections_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',
  model_version TEXT NOT NULL,
  settlement_checked_at TEXT,
  settlement_source TEXT
);
CREATE INDEX IF NOT EXISTS idx_daily_doubles_published ON daily_doubles(published_at DESC);
