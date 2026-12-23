-- One row per user, so nobody can have two drafts. The row is never deleted: its version only grows,
-- so an old Confirm button can never match a newer draft.
CREATE TABLE drafts (
    user_id bigint PRIMARY KEY REFERENCES users (id),
    version integer NOT NULL DEFAULT 0 CHECK (version >= 0),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE draft_lines (
    user_id bigint NOT NULL REFERENCES drafts (user_id),
    product_id bigint NOT NULL REFERENCES products (id),
    units integer NOT NULL CHECK (units >= 1),
    -- The price the customer saw. Confirming compares it with the current one.
    unit_price integer NOT NULL CHECK (unit_price >= 1),
    PRIMARY KEY (user_id, product_id)
);
