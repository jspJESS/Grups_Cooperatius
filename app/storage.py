"""Persistència en SQLite per a configuració de la sessió i resultats dels alumnes."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def get_default_db_path() -> str:
    return os.environ.get("DATABASE_PATH", "data/grups_cooperatius.db")


class Storage:
    def __init__(self, db_path: str | None = None, default_access_code: str | None = None) -> None:
        self.db_path = db_path or get_default_db_path()
        self.default_access_code = (
            default_access_code if default_access_code is not None else os.environ.get("ACCESS_CODE", "TUTORIA2026")
        ).strip()
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS submissions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_name TEXT NOT NULL,
                    class_group TEXT NOT NULL DEFAULT '',
                    answers_json TEXT NOT NULL,
                    results_json TEXT NOT NULL,
                    predominant_color TEXT NOT NULL,
                    secondary_color TEXT NOT NULL,
                    vermell_score INTEGER NOT NULL,
                    groc_score INTEGER NOT NULL,
                    verd_score INTEGER NOT NULL,
                    blau_score INTEGER NOT NULL,
                    total_score INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            # Inicialitzem el codi d'accés i l'estat només si encara no existeixen
            existing_code = conn.execute(
                "SELECT value FROM settings WHERE key = 'access_code'"
            ).fetchone()
            if existing_code is None:
                conn.execute(
                    "INSERT INTO settings (key, value) VALUES ('access_code', ?)",
                    (self.default_access_code,),
                )
            existing_open = conn.execute(
                "SELECT value FROM settings WHERE key = 'is_open'"
            ).fetchone()
            if existing_open is None:
                conn.execute(
                    "INSERT INTO settings (key, value) VALUES ('is_open', '1')"
                )

    def get_session_config(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            data = {row["key"]: row["value"] for row in rows}
            return {
                "access_code": data.get("access_code", self.default_access_code),
                "is_open": data.get("is_open", "1") == "1",
            }

    def update_session_config(self, access_code: str | None = None, is_open: bool | None = None) -> dict[str, Any]:
        with self._connect() as conn:
            if access_code is not None:
                cleaned = access_code.strip()
                if not cleaned:
                    raise ValueError("El codi d'accés no pot estar buit.")
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('access_code', ?)",
                    (cleaned,),
                )
            if is_open is not None:
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES ('is_open', ?)",
                    ("1" if is_open else "0",),
                )
        return self.get_session_config()

    def verify_access_code(self, code: str) -> tuple[bool, str]:
        cfg = self.get_session_config()
        if not cfg["is_open"]:
            return False, "El test està tancat temporalment pel professorat."
        if code.strip().casefold() != cfg["access_code"].strip().casefold():
            return False, "Codi d'accés incorrecte. Comprova'l amb el teu professor/a."
        return True, "OK"

    def save_submission(
        self,
        student_name: str,
        class_group: str,
        answers: dict[str, int],
        results: dict[str, Any],
    ) -> dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        sums = results["sums"]
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO submissions (
                    student_name, class_group, answers_json, results_json,
                    predominant_color, secondary_color,
                    vermell_score, groc_score, verd_score, blau_score, total_score,
                    created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    student_name.strip(),
                    class_group.strip(),
                    json.dumps(answers, ensure_ascii=False),
                    json.dumps(results, ensure_ascii=False),
                    results["predominant_color"],
                    results["secondary_color"],
                    sums["vermell"],
                    sums["groc"],
                    sums["verd"],
                    sums["blau"],
                    results["total_score"],
                    now_iso,
                ),
            )
            submission_id = cursor.lastrowid
        return {
            "id": submission_id,
            "student_name": student_name.strip(),
            "class_group": class_group.strip(),
            "created_at": now_iso,
            **results,
        }

    def list_submissions(self, class_group: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if class_group and class_group.strip():
                rows = conn.execute(
                    "SELECT * FROM submissions WHERE class_group = ? ORDER BY id DESC",
                    (class_group.strip(),),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM submissions ORDER BY id DESC"
                ).fetchall()
        return [self._row_to_dict(row) for row in rows]

    def get_submission(self, submission_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM submissions WHERE id = ?", (submission_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def delete_submission(self, submission_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM submissions WHERE id = ?", (submission_id,))
            return cursor.rowcount > 0

    def clear_submissions(self, class_group: str | None = None) -> int:
        with self._connect() as conn:
            if class_group and class_group.strip():
                cursor = conn.execute(
                    "DELETE FROM submissions WHERE class_group = ?", (class_group.strip(),)
                )
            else:
                cursor = conn.execute("DELETE FROM submissions")
            return cursor.rowcount

    def list_class_groups(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT DISTINCT class_group FROM submissions WHERE class_group != '' ORDER BY class_group"
            ).fetchall()
        return [row["class_group"] for row in rows]

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
        results = json.loads(row["results_json"])
        answers = json.loads(row["answers_json"])
        return {
            "id": row["id"],
            "student_name": row["student_name"],
            "class_group": row["class_group"],
            "created_at": row["created_at"],
            "answers": answers,
            **results,
        }
