import time
import storage

TOP_N = 10


def get_top(n=TOP_N):
    rows = storage.get_leaderboard(n)
    for i, row in enumerate(rows):
        row["rank"] = i + 1
    return rows


def get_rank(player_id):
    rows = storage.get_leaderboard(limit=10000)
    for i, row in enumerate(rows):
        if row.get("player_id") == player_id:
            return i + 1
    return None


def summary_stats():
    with storage._connect() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS total_attempts,"
            " COUNT(DISTINCT player_id) AS unique_players,"
            " MAX(score) AS top_score,"
            " MAX(force_kg) AS top_force,"
            " AVG(score) AS avg_score"
            " FROM attempts"
        ).fetchone()
    return {
        "total_attempts": row["total_attempts"],
        "unique_players": row["unique_players"],
        "top_score": row["top_score"],
        "top_force": row["top_force"],
        "avg_score": round(row["avg_score"], 1) if row["avg_score"] is not None else 0.0,
    }


if __name__ == "__main__":
    from machine import UnlockController

    storage.init_db()
    print(get_top())
    print(summary_stats())

    ctrl = UnlockController()
    ctrl.unlock()
    time.sleep(1)
    ctrl.cleanup()
