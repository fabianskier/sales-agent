-- One row per call to Claude. It never stores what the customer or Claude wrote.
CREATE TABLE claude_calls (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at timestamptz NOT NULL,
    user_id bigint NOT NULL REFERENCES users (id),
    model text NOT NULL,
    duration_ms integer NOT NULL CHECK (duration_ms >= 0),
    -- Anthropic's id for the call, to ask them about it.
    request_id text,
    -- A call either finished, and we know its cost, or failed. A failed one may have been billed: we cannot know.
    input_tokens integer CHECK (input_tokens >= 0),
    output_tokens integer CHECK (output_tokens >= 0),
    cost_usd numeric CHECK (cost_usd >= 0),
    stop_reason text,
    error text,
    CHECK ((error IS NULL) = (cost_usd IS NOT NULL)),
    CHECK (num_nulls(input_tokens, output_tokens, cost_usd) IN (0, 3))
);

-- To add up what was spent in a day.
CREATE INDEX claude_calls_started_at_idx ON claude_calls (started_at);
