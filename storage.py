import sqlite3
import time
import uuid
import os

import config


def _connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    with open(schema_path, "r") as f:
        sql = f.read()
    with _connect() as conn:
        conn.executescript(sql)


def create_payment(player_id, provider):
    payment_id = str(uuid.uuid4())
    with _connect() as conn:
        conn.execute(
            "INSERT INTO payments (id, player_id, amount, status, provider, created_at)"
            " VALUES (?, ?, ?, 'pending', ?, ?)",
            (payment_id, player_id, config.STRIKE_PRICE, provider, time.time()),
        )
    return payment_id


def confirm_payment(payment_id):
    with _connect() as conn:
        conn.execute(
            "UPDATE payments SET status='paid', paid_at=? WHERE id=?",
            (time.time(), payment_id),
        )


def save_attempt(player_id, payment_id, force_kg, score, category):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO attempts"
            " (player_id, payment_id, force_kg, score, category, played_at, machine_id)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (player_id, payment_id, force_kg, score, category, time.time(), config.MACHINE_ID),
        )


def get_leaderboard(limit=10):
    with _connect() as conn:
        rows = conn.execute(
            "SELECT p.id AS player_id, p.nickname, MAX(a.score) AS best_score,"
            " MAX(a.force_kg) AS best_force, COUNT(a.id) AS attempts"
            " FROM attempts a"
            " JOIN players p ON p.id = a.player_id"
            " GROUP BY a.player_id"
            " ORDER BY best_score DESC"
            " LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_player_best(player_id):
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM attempts WHERE player_id=? ORDER BY score DESC LIMIT 1",
            (player_id,),
        ).fetchone()
    return dict(row) if row else None


def get_or_create_player(nickname, phone=None):
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM players WHERE nickname=? LIMIT 1", (nickname,)
        ).fetchone()
        if row:
            return dict(row)
        conn.execute(
            "INSERT INTO players (nickname, phone, created_at) VALUES (?, ?, ?)",
            (nickname, phone, time.time()),
        )
        row = conn.execute(
            "SELECT * FROM players WHERE nickname=? LIMIT 1", (nickname,)
        ).fetchone()
    return dict(row)


if __name__ == "__main__":
    init_db()

    tony = get_or_create_player("Tony")
    mike = get_or_create_player("Mike")
    zhang = get_or_create_player("Zhang Wei")

    for player, force, score in [
        (tony, 38.5, 420),
        (mike, 72.1, 890),
        (zhang, 130.0, 1650),
    ]:
        pid = create_payment(player["id"], "wechat")
        confirm_payment(pid)
        category = "beginner" if score < 600 else "amateur" if score < 1200 else "champion"
        save_attempt(player["id"], pid, force, score, category)

    for entry in get_leaderboard():
        print(entry)
