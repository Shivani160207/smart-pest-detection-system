
import sqlite3
import json

from pathlib import Path
from datetime import datetime


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_PATH = DATA_DIR / "plantcare_history.db"


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prediction_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            prediction_type TEXT NOT NULL,
            predicted_label TEXT NOT NULL,
            confidence REAL NOT NULL,
            crop TEXT,
            image_filename TEXT NOT NULL,
            top_predictions TEXT,
            recommendation TEXT,
            created_at TEXT NOT NULL
        )
    """)

    # Migrate existing databases safely.
    cursor.execute("PRAGMA table_info(prediction_history)")
    columns = [column["name"] for column in cursor.fetchall()]

    if "user_id" not in columns:
        cursor.execute("""
            ALTER TABLE prediction_history
            ADD COLUMN user_id INTEGER
        """)

    conn.commit()
    conn.close()


def save_prediction(
    user_id,
    prediction_type,
    predicted_label,
    confidence,
    image_filename,
    top_predictions=None,
    crop=None,
    recommendation=None
):
    conn = get_connection()
    cursor = conn.cursor()

    top_predictions_json = (
        json.dumps(top_predictions)
        if top_predictions is not None
        else None
    )

    recommendation_json = (
        json.dumps(recommendation)
        if recommendation is not None
        else None
    )

    created_at = datetime.now().astimezone().isoformat(
        timespec="seconds"
    )

    cursor.execute("""
        INSERT INTO prediction_history (
            user_id,
            prediction_type,
            predicted_label,
            confidence,
            crop,
            image_filename,
            top_predictions,
            recommendation,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        user_id,
        prediction_type,
        predicted_label,
        confidence,
        crop,
        image_filename,
        top_predictions_json,
        recommendation_json,
        created_at
    ))

    prediction_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return prediction_id


def get_all_predictions(user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM prediction_history
        WHERE user_id = ?
        ORDER BY id DESC
    """, (user_id,))

    records = [dict(row) for row in cursor.fetchall()]
    conn.close()

    for record in records:
        if record.get("top_predictions"):
            record["top_predictions"] = json.loads(
                record["top_predictions"]
            )

        if record.get("recommendation"):
            record["recommendation"] = json.loads(
                record["recommendation"]
            )

    return records


def get_prediction_by_id(prediction_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM prediction_history
        WHERE id = ? AND user_id = ?
    """, (prediction_id, user_id))

    row = cursor.fetchone()
    conn.close()

    if row is None:
        return None

    record = dict(row)

    if record.get("top_predictions"):
        record["top_predictions"] = json.loads(
            record["top_predictions"]
        )

    if record.get("recommendation"):
        record["recommendation"] = json.loads(
            record["recommendation"]
        )

    return record


def delete_prediction(prediction_id, user_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM prediction_history
        WHERE id = ? AND user_id = ?
    """, (prediction_id, user_id))

    deleted = cursor.rowcount > 0

    conn.commit()
    conn.close()

    return deleted
