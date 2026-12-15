CREATE TABLE IF NOT EXISTS collection_users (
 id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
 recovery_hash TEXT NOT NULL, created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS collection_sessions (
 token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE,
 expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS collection_sessions_user ON collection_sessions(user_id);
CREATE TABLE IF NOT EXISTS collection_knives (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE,
 details TEXT NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS collection_knives_user ON collection_knives(user_id);
CREATE TABLE IF NOT EXISTS collection_limits (key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires_at INTEGER NOT NULL);
