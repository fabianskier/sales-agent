CREATE TABLE shops (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL
);

CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username text NOT NULL UNIQUE CHECK (username = lower(username)),
    name text NOT NULL,
    role text NOT NULL CHECK (role IN ('buyer', 'owner', 'admin')),
    shop_id bigint REFERENCES shops (id),
    -- Buyers and owners belong to a shop. Admins work for the distributor and do not.
    CONSTRAINT users_shop_matches_role CHECK ((role = 'admin') = (shop_id IS NULL))
);

CREATE INDEX users_shop_id_idx ON users (shop_id);
