PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash BLOB NOT NULL,
    salt          BLOB NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('ADMIN','CUSTOMER','AGENT')),
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS customers (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL UNIQUE REFERENCES users(id),
    name       TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phone      TEXT,
    address    TEXT,
    is_active  INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS agents (
    id         TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL UNIQUE REFERENCES users(id),
    name       TEXT NOT NULL,
    email      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    is_active  INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS auth_tokens (
    token      TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id          TEXT PRIMARY KEY,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT,
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS sla_policies (
    priority     TEXT PRIMARY KEY CHECK (priority IN ('LOW','MEDIUM','HIGH','URGENT')),
    target_hours INTEGER NOT NULL CHECK (target_hours > 0)
);

CREATE TABLE IF NOT EXISTS complaints (
    id                TEXT PRIMARY KEY,
    title             TEXT NOT NULL,
    description       TEXT NOT NULL,
    category_id       TEXT NOT NULL REFERENCES categories(id),
    customer_id       TEXT NOT NULL REFERENCES customers(id),
    assigned_agent_id TEXT REFERENCES agents(id),
    status            TEXT NOT NULL DEFAULT 'SUBMITTED' CHECK (status IN
        ('SUBMITTED','UNDER_REVIEW','IN_PROGRESS','WAITING_FOR_CUSTOMER',
         'RESOLVED','REOPENED','CLOSED','REJECTED')),
    priority          TEXT NOT NULL DEFAULT 'MEDIUM' REFERENCES sla_policies(priority),
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    first_response_at TEXT,
    resolved_at       TEXT,
    reopened_at       TEXT,
    closed_at         TEXT
);

CREATE TABLE IF NOT EXISTS complaint_history (
    id             TEXT PRIMARY KEY,
    complaint_id   TEXT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    change_type    TEXT NOT NULL CHECK (change_type IN ('STATUS','ASSIGNMENT','PRIORITY')),
    previous_value TEXT,
    new_value      TEXT,
    actor_user_id  TEXT NOT NULL,
    reason         TEXT,
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS comments (
    id             TEXT PRIMARY KEY,
    complaint_id   TEXT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    author_user_id TEXT NOT NULL REFERENCES users(id),
    content        TEXT NOT NULL,
    type           TEXT NOT NULL CHECK (type IN ('PUBLIC','INTERNAL')),
    created_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS resolutions (
    id                  TEXT PRIMARY KEY,
    complaint_id        TEXT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    resolved_by_user_id TEXT NOT NULL REFERENCES users(id),
    resolution_details  TEXT NOT NULL,
    resolved_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS feedback (
    id           TEXT PRIMARY KEY,
    complaint_id TEXT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    customer_id  TEXT NOT NULL REFERENCES customers(id),
    agent_id     TEXT REFERENCES agents(id),
    rating       INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment      TEXT,
    created_at   TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS escalations (
    id                     TEXT PRIMARY KEY,
    complaint_id           TEXT NOT NULL REFERENCES complaints(id) ON DELETE CASCADE,
    event_type             TEXT NOT NULL,
    priority_at_escalation TEXT NOT NULL,
    deadline               TEXT NOT NULL,
    created_at             TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id                TEXT PRIMARY KEY,
    recipient_user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type              TEXT NOT NULL,
    message           TEXT NOT NULL,
    complaint_id      TEXT REFERENCES complaints(id) ON DELETE CASCADE,
    is_read           INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0,1)),
    created_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id            TEXT PRIMARY KEY,
    actor_user_id TEXT,
    actor_role    TEXT NOT NULL,
    action        TEXT NOT NULL,
    entity_type   TEXT NOT NULL,
    entity_id     TEXT,
    timestamp     TEXT NOT NULL,
    details       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_events (
    event_type TEXT NOT NULL,
    user_id    TEXT,
    created_at TEXT NOT NULL,
    details    TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_complaints_customer ON complaints(customer_id);
CREATE INDEX IF NOT EXISTS idx_complaints_agent    ON complaints(assigned_agent_id);
CREATE INDEX IF NOT EXISTS idx_complaints_status   ON complaints(status);
CREATE INDEX IF NOT EXISTS idx_comments_complaint  ON comments(complaint_id);
CREATE INDEX IF NOT EXISTS idx_history_complaint   ON complaint_history(complaint_id);
CREATE INDEX IF NOT EXISTS idx_notifications_user  ON notifications(recipient_user_id);

INSERT OR IGNORE INTO sla_policies VALUES
    ('URGENT', 4), ('HIGH', 24), ('MEDIUM', 48), ('LOW', 72);

INSERT OR IGNORE INTO categories (id, name) VALUES
    (lower(hex(randomblob(16))), 'Technical Support'),
    (lower(hex(randomblob(16))), 'Billing'),
    (lower(hex(randomblob(16))), 'Delivery'),
    (lower(hex(randomblob(16))), 'Account Issues'),
    (lower(hex(randomblob(16))), 'Product Quality'),
    (lower(hex(randomblob(16))), 'Other');