CREATE SCHEMA IF NOT EXISTS source;
CREATE SCHEMA IF NOT EXISTS warehouse;

CREATE TABLE IF NOT EXISTS source.products (
    product_id BIGINT PRIMARY KEY,
    product_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS source.orders (
    order_id BIGINT PRIMARY KEY,
    order_date DATE NOT NULL,
    order_status TEXT NOT NULL
        CHECK (order_status IN ('PENDING', 'COMPLETED', 'CANCELLED'))
);

CREATE TABLE IF NOT EXISTS source.order_lines (
    order_line_id BIGINT PRIMARY KEY,
    order_id BIGINT NOT NULL REFERENCES source.orders(order_id),
    product_id BIGINT NOT NULL REFERENCES source.products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE IF NOT EXISTS warehouse.dim_product (
    product_id BIGINT PRIMARY KEY,
    product_name TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS warehouse.fact_order_lines (
    order_line_id BIGINT PRIMARY KEY,
    order_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL REFERENCES warehouse.dim_product(product_id),
    order_date DATE NOT NULL,
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price NUMERIC(12, 2) NOT NULL CHECK (unit_price >= 0),
    order_status TEXT NOT NULL
);
