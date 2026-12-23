CREATE TABLE products (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code text NOT NULL UNIQUE,
    name text NOT NULL,
    category text NOT NULL CHECK (category IN ('cleaning', 'building', 'lighting', 'sweets')),
    unit_price integer NOT NULL CHECK (unit_price >= 1),
    units_per_box integer NOT NULL CHECK (units_per_box >= 1),
    stock_units integer NOT NULL CHECK (stock_units >= 0)
);
