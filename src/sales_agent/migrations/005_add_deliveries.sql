CREATE TABLE delivery_zones (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text NOT NULL UNIQUE,
    -- 1 is Monday and 7 is Sunday.
    weekdays smallint[] NOT NULL
        CHECK (cardinality(weekdays) >= 1 AND weekdays <@ '{1,2,3,4,5,6,7}'::smallint[])
);

INSERT INTO delivery_zones (name, weekdays) VALUES ('Luque', '{2,5}'), ('San Lorenzo', '{1,4}');

-- Shops created before zones existed go to Luque.
ALTER TABLE shops ADD COLUMN zone_id bigint REFERENCES delivery_zones (id);
UPDATE shops SET zone_id = (SELECT id FROM delivery_zones WHERE name = 'Luque');
ALTER TABLE shops ALTER COLUMN zone_id SET NOT NULL;

ALTER TABLE drafts ADD COLUMN delivery_date date;
ALTER TABLE orders ADD COLUMN delivery_date date NOT NULL;
