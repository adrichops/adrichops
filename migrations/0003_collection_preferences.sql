CREATE TABLE IF NOT EXISTS collection_preferences (
 user_id TEXT PRIMARY KEY REFERENCES collection_users(id) ON DELETE CASCADE,
 email TEXT NOT NULL DEFAULT '',
 email_opt_in INTEGER NOT NULL DEFAULT 0 CHECK (email_opt_in IN (0,1)),
 consent_version TEXT, consent_at INTEGER, terms_version TEXT, terms_at INTEGER,
 updated_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS collection_email_choices (
 id TEXT PRIMARY KEY,
 user_id TEXT NOT NULL REFERENCES collection_users(id) ON DELETE CASCADE,
 email TEXT NOT NULL, opted_in INTEGER NOT NULL CHECK (opted_in IN (0,1)),
 policy_version TEXT NOT NULL, recorded_at INTEGER NOT NULL
);
-- Knife details JSON now accepts status=owned|wishlist. Legacy entries default to owned.
