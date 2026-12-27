CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    source_order INTEGER NOT NULL UNIQUE,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price INTEGER NOT NULL CHECK (price >= 0),
    in_stock BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY,
    customer_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    area TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL,
    placed_on DATE NOT NULL,
    delivered_on DATE,
    delivery_fee INTEGER NOT NULL CHECK (delivery_fee >= 0),
    total INTEGER NOT NULL CHECK (total >= 0)
);

CREATE TABLE IF NOT EXISTS order_items (
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    source_order INTEGER NOT NULL,
    sku TEXT NOT NULL REFERENCES products(sku),
    qty INTEGER NOT NULL CHECK (qty > 0),
    price INTEGER NOT NULL CHECK (price >= 0),
    PRIMARY KEY (order_id, sku),
    UNIQUE (order_id, source_order)
);

CREATE TABLE IF NOT EXISTS id_counters (
    name TEXT PRIMARY KEY,
    value BIGINT NOT NULL CHECK (value >= 0)
);

INSERT INTO id_counters (name, value)
VALUES ('refund', 0), ('ticket', 0)
ON CONFLICT (name) DO NOTHING;

CREATE TABLE IF NOT EXISTS refunds (
    refund_number BIGINT PRIMARY KEY,
    refund_id TEXT NOT NULL UNIQUE,
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    sku TEXT NOT NULL,
    reason TEXT NOT NULL,
    amount INTEGER NOT NULL CHECK (amount >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (order_id, sku) REFERENCES order_items(order_id, sku),
    UNIQUE (order_id, sku)
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_number BIGINT PRIMARY KEY,
    ticket_id TEXT NOT NULL UNIQUE,
    summary TEXT NOT NULL CHECK (char_length(summary) BETWEEN 1 AND 200),
    category TEXT NOT NULL,
    priority TEXT NOT NULL,
    order_id TEXT REFERENCES orders(order_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS staff_sessions (
    token_hash BYTEA PRIMARY KEY,
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_approvals (
    thread_id UUID PRIMARY KEY,
    actions JSONB NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS audit_events (
    event_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event TEXT NOT NULL,
    level TEXT NOT NULL CHECK (level IN ('INFO', 'WARNING', 'ERROR')),
    thread_id TEXT,
    record JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS thread_locks (
    thread_id UUID PRIMARY KEY,
    owner_token TEXT NOT NULL,
    lease_expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS audit_events_created_at_idx
    ON audit_events (created_at);
CREATE INDEX IF NOT EXISTS pending_approvals_updated_at_idx
    ON pending_approvals (updated_at);
