import aiosqlite
from datetime import datetime, timedelta, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


class Database:
    def __init__(self, path: str) -> None:
        self.path = path

    async def init(self) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id INTEGER PRIMARY KEY,
                    created_at TEXT,
                    last_seen_at TEXT,
                    language TEXT NOT NULL DEFAULT 'uz',
                    language_chosen INTEGER NOT NULL DEFAULT 0,
                    city_name TEXT,
                    lat REAL,
                    lon REAL,
                    favorite_city TEXT,
                    reminder_morning INTEGER NOT NULL DEFAULT 0,
                    reminder_midday INTEGER NOT NULL DEFAULT 0,
                    reminder_evening INTEGER NOT NULL DEFAULT 0,
                    last_morning_date TEXT,
                    last_midday_date TEXT,
                    last_evening_date TEXT
                )
                """
            )
            await db.commit()
            try:
                await db.execute(
                    "ALTER TABLE users ADD COLUMN language_chosen INTEGER NOT NULL DEFAULT 0"
                )
                await db.commit()
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE users ADD COLUMN created_at TEXT")
                await db.commit()
            except Exception:
                pass
            try:
                await db.execute("ALTER TABLE users ADD COLUMN last_seen_at TEXT")
                await db.commit()
            except Exception:
                pass

    async def ensure_user(self, user_id: int) -> None:
        now = utc_now_iso()
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO users(user_id, created_at, last_seen_at) VALUES(?, ?, ?)",
                (user_id, now, now),
            )
            await db.commit()

    async def touch_user(self, user_id: int) -> None:
        now = utc_now_iso()
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET last_seen_at = ? WHERE user_id = ?",
                (now, user_id),
            )
            await db.commit()

    async def get_user(self, user_id: int) -> dict | None:
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)) as cur:
                row = await cur.fetchone()
            return dict(row) if row else None

    async def set_language(self, user_id: int, language: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET language = ?, language_chosen = 1 WHERE user_id = ?",
                (language, user_id),
            )
            await db.commit()

    async def set_location(self, user_id: int, city_name: str, lat: float, lon: float) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET city_name = ?, lat = ?, lon = ? WHERE user_id = ?",
                (city_name, lat, lon, user_id),
            )
            await db.commit()

    async def set_favorite_city(self, user_id: int, city_name: str) -> None:
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "UPDATE users SET favorite_city = ? WHERE user_id = ?",
                (city_name, user_id),
            )
            await db.commit()

    async def set_reminder(self, user_id: int, name: str, enabled: bool) -> None:
        if name not in ("morning", "midday", "evening"):
            return
        column = f"reminder_{name}"
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                f"UPDATE users SET {column} = ? WHERE user_id = ?",
                (1 if enabled else 0, user_id),
            )
            await db.commit()

    async def due_users(self, reminder_name: str, today: str) -> list[dict]:
        if reminder_name not in ("morning", "midday", "evening"):
            return []
        rem_col = f"reminder_{reminder_name}"
        sent_col = f"last_{reminder_name}_date"
        query = (
            f"SELECT * FROM users "
            f"WHERE {rem_col} = 1 AND city_name IS NOT NULL "
            f"AND ({sent_col} IS NULL OR {sent_col} != ?)"
        )
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(query, (today,)) as cur:
                rows = await cur.fetchall()
            return [dict(r) for r in rows]

    async def mark_reminder_sent(self, user_id: int, reminder_name: str, today: str) -> None:
        if reminder_name not in ("morning", "midday", "evening"):
            return
        sent_col = f"last_{reminder_name}_date"
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                f"UPDATE users SET {sent_col} = ? WHERE user_id = ?",
                (today, user_id),
            )
            await db.commit()

    async def get_admin_stats(self) -> dict:
        now = datetime.now(timezone.utc)
        active_24h = (now - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
        active_7d = (now - timedelta(days=7)).strftime("%Y-%m-%d %H:%M:%S")
        async with aiosqlite.connect(self.path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT COUNT(*) AS c FROM users") as cur:
                totals = await cur.fetchone()
            async with db.execute(
                "SELECT COUNT(*) AS c FROM users WHERE last_seen_at IS NOT NULL AND last_seen_at >= ?",
                (active_24h,),
            ) as cur:
                a24 = await cur.fetchone()
            async with db.execute(
                "SELECT COUNT(*) AS c FROM users WHERE last_seen_at IS NOT NULL AND last_seen_at >= ?",
                (active_7d,),
            ) as cur:
                a7 = await cur.fetchone()
            async with db.execute(
                """
                SELECT
                    SUM(reminder_morning) AS morning,
                    SUM(reminder_midday) AS midday,
                    SUM(reminder_evening) AS evening,
                    SUM(CASE WHEN reminder_morning=1 OR reminder_midday=1 OR reminder_evening=1 THEN 1 ELSE 0 END) AS any_reminder
                FROM users
                """
            ) as cur:
                rem = await cur.fetchone()
        return {
            "total_users": int((totals["c"] if totals else 0) or 0),
            "active_24h": int((a24["c"] if a24 else 0) or 0),
            "active_7d": int((a7["c"] if a7 else 0) or 0),
            "reminder_morning": int((rem["morning"] if rem else 0) or 0),
            "reminder_midday": int((rem["midday"] if rem else 0) or 0),
            "reminder_evening": int((rem["evening"] if rem else 0) or 0),
            "any_reminder": int((rem["any_reminder"] if rem else 0) or 0),
        }
