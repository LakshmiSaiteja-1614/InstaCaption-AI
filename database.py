import sqlite3
import json

DATABASE_NAME = "instacaption.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    return connection


def get_dashboard_stats(user_id):
    connection = get_connection()

    total_sessions = connection.execute("""
        SELECT COUNT(*) AS total
        FROM caption_history
        WHERE user_id = ?
    """, (user_id,)).fetchone()["total"]

    tone_result = connection.execute("""
        SELECT tone, COUNT(*) AS total
        FROM caption_history
        WHERE user_id = ?
        GROUP BY tone
        ORDER BY total DESC
        LIMIT 1
    """, (user_id,)).fetchone()

    recent_records = connection.execute("""
        SELECT *
        FROM caption_history
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 5
    """, (user_id,)).fetchall()

    total_captions = connection.execute("""
        SELECT captions
        FROM caption_history
        WHERE user_id = ?
    """, (user_id,)).fetchall()

    caption_count = 0

    for record in total_captions:
        try:
            caption_count += len(json.loads(record["captions"]))
        except (ValueError, TypeError):
            continue

    connection.close()

    return {
        "total_sessions": total_sessions,
        "total_captions": caption_count,
        "favorite_tone": tone_result["tone"] if tone_result else "Not available",
        "recent_records": recent_records
    }

def create_table():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS caption_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            description TEXT NOT NULL,
            tone TEXT NOT NULL,
            captions TEXT NOT NULL,
            hashtags TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Update an older database without deleting existing records.
    columns = [
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(caption_history)"
        ).fetchall()
    ]

    if "user_id" not in columns:
        connection.execute("""
            ALTER TABLE caption_history
            ADD COLUMN user_id INTEGER REFERENCES users(id)
        """)

    connection.commit()
    connection.close()


def save_caption(user_id, description, tone, captions, hashtags):
    connection = get_connection()

    connection.execute("""
        INSERT INTO caption_history
        (user_id, description, tone, captions, hashtags)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, description, tone, captions, hashtags))

    connection.commit()
    connection.close()


def get_history(user_id):
    connection = get_connection()

    records = connection.execute("""
        SELECT *
        FROM caption_history
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,)).fetchall()

    connection.close()
    return records


def delete_history(history_id, user_id):
    connection = get_connection()

    cursor = connection.execute("""
        DELETE FROM caption_history
        WHERE id = ? AND user_id = ?
    """, (history_id, user_id))

    connection.commit()
    deleted = cursor.rowcount > 0
    connection.close()

    return deleted


create_table()
