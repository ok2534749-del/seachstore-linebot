CREATE TABLE stores (
    store_id SERIAL PRIMARY KEY,
    store_name TEXT NOT NULL UNIQUE,
    tags TEXT[] DEFAULT '{}',
    city TEXT,
    district TEXT,
    zipcode TEXT
);

CREATE INDEX idx_stores_tags ON stores USING GIN (tags);

CREATE TABLE menu (
    id SERIAL PRIMARY KEY,
    store_id INTEGER REFERENCES stores(store_id),
    item_name TEXT NOT NULL,
    price INTEGER NOT NULL,
    UNIQUE (store_id, item_name)
);

CREATE TABLE admins (
    line_user_id TEXT PRIMARY KEY
);
