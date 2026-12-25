ALTER TABLE users
    -- Empty means that this user cannot log in yet.
    ADD COLUMN password_hash text,
    ADD COLUMN failed_logins integer NOT NULL DEFAULT 0 CHECK (failed_logins >= 0),
    ADD COLUMN last_failed_login timestamptz;

-- The browser keeps the token. We only keep its hash, so reading this table is not enough to enter as someone.
CREATE TABLE sessions (
    token_hash bytea PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users (id),
    expires_at timestamptz NOT NULL
);

CREATE INDEX sessions_user_id_idx ON sessions (user_id);
