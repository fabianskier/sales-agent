-- The owner of the distributor sees every order. Only an admin can also read the conversations.
ALTER TABLE users
    DROP CONSTRAINT users_role_check,
    DROP CONSTRAINT users_shop_matches_role,
    ADD CONSTRAINT users_role_check CHECK (role IN ('buyer', 'owner', 'distributor', 'admin')),
    ADD CONSTRAINT users_shop_matches_role CHECK ((role IN ('distributor', 'admin')) = (shop_id IS NULL));
