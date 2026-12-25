CREATE TABLE conversations (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id bigint NOT NULL REFERENCES users (id),
    updated_at timestamptz NOT NULL DEFAULT now(),
    is_open boolean NOT NULL DEFAULT true,
    -- What Claude had read when the conversation started: the model, the instructions and the tools.
    setup_hash text NOT NULL,
    -- json and not jsonb: Claude's messages must go back exactly as they came.
    messages json NOT NULL,
    -- The same conversation as the screen shows it, with the steps of the agent.
    entries json NOT NULL,
    cost_usd numeric NOT NULL DEFAULT 0 CHECK (cost_usd >= 0)
);

CREATE UNIQUE INDEX conversations_one_open_per_user ON conversations (user_id) WHERE is_open;
CREATE INDEX conversations_updated_at_idx ON conversations (updated_at);
