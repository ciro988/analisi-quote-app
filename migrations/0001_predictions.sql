CREATE TABLE IF NOT EXISTS predictions (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  stake REAL NOT NULL DEFAULT 0,
  target REAL NOT NULL DEFAULT 0,
  competitions_json TEXT NOT NULL,
  picks_json TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending'
);
CREATE INDEX IF NOT EXISTS idx_predictions_created_at ON predictions(created_at DESC);
