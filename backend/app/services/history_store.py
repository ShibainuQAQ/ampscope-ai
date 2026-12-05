import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.schemas.analysis import HistoryRecord


def _init_db(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS diagnosis_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                filename TEXT NOT NULL,
                mapping_json TEXT,
                metrics_json TEXT NOT NULL,
                diagnosis TEXT NOT NULL,
                model TEXT NOT NULL
            )
            """
        )
        conn.commit()


def save_history_record(
    db_path: Path,
    filename: str,
    mapping: dict[str, Any] | None,
    metrics: dict[str, Any],
    diagnosis: str,
    model: str,
) -> int:
    """Insert a diagnosis session record into SQLite and return its ID."""
    _init_db(db_path)
    created_at = datetime.now(UTC).isoformat()
    with closing(sqlite3.connect(db_path)) as conn:
        cursor = conn.execute(
            """
            INSERT INTO diagnosis_history (
                created_at, filename, mapping_json, metrics_json, diagnosis, model
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                created_at,
                filename,
                json.dumps(mapping, ensure_ascii=False) if mapping is not None else None,
                json.dumps(metrics, ensure_ascii=False),
                diagnosis,
                model,
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)


def list_history_records(db_path: Path, limit: int = 50) -> list[HistoryRecord]:
    """Return recent diagnosis history records ordered newest first."""
    _init_db(db_path)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, created_at, filename, mapping_json, metrics_json, diagnosis, model
            FROM diagnosis_history
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [_row_to_record(row) for row in rows]


def get_history_record(db_path: Path, record_id: int) -> HistoryRecord | None:
    """Fetch a single diagnosis history record by ID."""
    _init_db(db_path)
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT id, created_at, filename, mapping_json, metrics_json, diagnosis, model
            FROM diagnosis_history
            WHERE id = ?
            """,
            (record_id,),
        ).fetchone()
    return _row_to_record(row) if row is not None else None


def _row_to_record(row: sqlite3.Row) -> HistoryRecord:
    return HistoryRecord(
        id=int(row["id"]),
        created_at=str(row["created_at"]),
        filename=str(row["filename"]),
        mapping=json.loads(row["mapping_json"]) if row["mapping_json"] else None,
        metrics=json.loads(row["metrics_json"]),
        diagnosis=str(row["diagnosis"]),
        model=str(row["model"]),
    )
