CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nickname TEXT NOT NULL,
    phone TEXT,
    created_at REAL
);

CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY,
    player_id INTEGER,
    amount REAL,
    status TEXT,
    provider TEXT,
    created_at REAL,
    paid_at REAL,
    FOREIGN KEY (player_id) REFERENCES players(id)
);

CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    player_id INTEGER,
    payment_id TEXT,
    force_kg REAL,
    score INTEGER,
    category TEXT,
    played_at REAL,
    machine_id TEXT,
    FOREIGN KEY (player_id) REFERENCES players(id),
    FOREIGN KEY (payment_id) REFERENCES payments(id)
);
