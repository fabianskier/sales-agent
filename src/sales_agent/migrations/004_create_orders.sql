CREATE TABLE orders (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users (id),
    shop_id bigint NOT NULL REFERENCES shops (id),
    draft_version integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    -- One draft version can become one order at most, however many times Confirm is pressed.
    UNIQUE (user_id, draft_version)
);

CREATE INDEX orders_shop_id_idx ON orders (shop_id);

-- Name and price are copied, so later catalog changes do not alter past orders.
CREATE TABLE order_lines (
    order_id bigint NOT NULL REFERENCES orders (id),
    product_id bigint NOT NULL REFERENCES products (id),
    product_name text NOT NULL,
    units integer NOT NULL CHECK (units >= 1),
    unit_price integer NOT NULL CHECK (unit_price >= 1),
    PRIMARY KEY (order_id, product_id)
);
