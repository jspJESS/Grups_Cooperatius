"""Persistència dual (PostgreSQL via DATABASE_URL o SQLite local) per a sessió, alumnes i grups."""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

ALL_GROUPS_SCOPE = "__all__"


def get_default_db_path() -> str:
    return os.environ.get("DATABASE_PATH", "data/grups_cooperatius.db")


def get_database_url() -> str:
    raw = os.environ.get("DATABASE_URL", "").strip()
    if raw.startswith("postgres://"):
        return "postgresql://" + raw[len("postgres://") :]
    return raw


class Storage:
    def __init__(
        self,
        db_path: str | None = None,
        default_access_code: str | None = None,
        database_url: str | None = None,
    ) -> None:
        resolved_url = get_database_url() if database_url is None else database_url.strip()
        if resolved_url.startswith("postgres://"):
            resolved_url = "postgresql://" + resolved_url[len("postgres://") :]

        self.database_url = resolved_url
        self.backend = "postgresql" if self.database_url else "sqlite"
        self.db_path = db_path or get_default_db_path()
        self.default_access_code = (
            default_access_code
            if default_access_code is not None
            else os.environ.get("ACCESS_CODE", "TUTORIA2026")
        ).strip()

        if self.backend == "sqlite":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _sql(self, query: str) -> str:
        return query.replace("?", "%s") if self.backend == "postgresql" else query

    @contextmanager
    def _connect(self) -> Iterator[Any]:
        if self.backend == "postgresql":
            import psycopg
            from psycopg.rows import dict_row

            conn = psycopg.connect(self.database_url, row_factory=dict_row)
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_db(self) -> None:
        id_col = (
            "SERIAL PRIMARY KEY"
            if self.backend == "postgresql"
            else "INTEGER PRIMARY KEY AUTOINCREMENT"
        )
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
                f"""
                CREATE TABLE IF NOT EXISTS submissions (
                    id {id_col},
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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS saved_groups (
                    scope TEXT PRIMARY KEY,
                    groups_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                self._sql(
                    "INSERT INTO settings (key, value) VALUES ('access_code', ?) ON CONFLICT (key) DO NOTHING"
                ),
                (self.default_access_code,),
            )
            conn.execute(
                "INSERT INTO settings (key, value) VALUES ('is_open', '1') ON CONFLICT (key) DO NOTHING"
            )

    def get_session_config(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()
            data = {row["key"]: row["value"] for row in rows}
            return {
                "access_code": data.get("access_code", self.default_access_code),
                "is_open": data.get("is_open", "1") == "1",
                "backend": self.backend,
            }

    def update_session_config(
        self, access_code: str | None = None, is_open: bool | None = None
    ) -> dict[str, Any]:
        with self._connect() as conn:
            if access_code is not None:
                cleaned = access_code.strip()
                if not cleaned:
                    raise ValueError("El codi d'accés no pot estar buit.")
                conn.execute(
                    self._sql(
                        """
                        INSERT INTO settings (key, value) VALUES ('access_code', ?)
                        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                        """
                    ),
                    (cleaned,),
                )
            if is_open is not None:
                conn.execute(
                    self._sql(
                        """
                        INSERT INTO settings (key, value) VALUES ('is_open', ?)
                        ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                        """
                    ),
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
        created_at: str | None = None,
    ) -> dict[str, Any]:
        now_iso = created_at or datetime.now(timezone.utc).isoformat(timespec="seconds")
        sums = results["sums"]
        with self._connect() as conn:
            row = conn.execute(
                self._sql(
                    """
                    INSERT INTO submissions (
                        student_name, class_group, answers_json, results_json,
                        predominant_color, secondary_color,
                        vermell_score, groc_score, verd_score, blau_score, total_score,
                        created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    RETURNING id
                    """
                ),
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
            ).fetchone()
            submission_id = row["id"]
        return {
            "id": submission_id,
            "student_name": student_name.strip(),
            "class_group": class_group.strip(),
            "created_at": now_iso,
            "answers": answers,
            **results,
        }

    def list_submissions(self, class_group: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if class_group and class_group.strip():
                rows = conn.execute(
                    self._sql("SELECT * FROM submissions WHERE class_group = ? ORDER BY id DESC"),
                    (class_group.strip(),),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM submissions ORDER BY id DESC").fetchall()
        return [self._row_to_dict(row) for row in rows]

    def get_submission(self, submission_id: int) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                self._sql("SELECT * FROM submissions WHERE id = ?"), (submission_id,)
            ).fetchone()
        return self._row_to_dict(row) if row else None

    def delete_submission(self, submission_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                self._sql("DELETE FROM submissions WHERE id = ?"), (submission_id,)
            )
            return cursor.rowcount > 0

    def clear_submissions(self, class_group: str | None = None) -> int:
        with self._connect() as conn:
            if class_group and class_group.strip():
                cursor = conn.execute(
                    self._sql("DELETE FROM submissions WHERE class_group = ?"),
                    (class_group.strip(),),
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

    # --- Grups cooperatius desats ---
    @staticmethod
    def _normalize_scope(class_group: str | None) -> str:
        cleaned = (class_group or "").strip()
        return cleaned if cleaned else ALL_GROUPS_SCOPE

    def save_groups(self, groups: list[dict[str, Any]], class_group: str | None = None) -> dict[str, Any]:
        scope = self._normalize_scope(class_group)
        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                self._sql(
                    """
                    INSERT INTO saved_groups (scope, groups_json, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT (scope) DO UPDATE
                    SET groups_json = EXCLUDED.groups_json, updated_at = EXCLUDED.updated_at
                    """
                ),
                (scope, json.dumps(groups, ensure_ascii=False), now_iso),
            )
        return {"scope": scope, "updated_at": now_iso, "groups": groups}

    def get_saved_groups(self, class_group: str | None = None) -> dict[str, Any]:
        scope = self._normalize_scope(class_group)
        with self._connect() as conn:
            row = conn.execute(
                self._sql("SELECT groups_json, updated_at FROM saved_groups WHERE scope = ?"),
                (scope,),
            ).fetchone()
        if not row:
            return {"scope": scope, "updated_at": None, "groups": []}
        return {
            "scope": scope,
            "updated_at": row["updated_at"],
            "groups": json.loads(row["groups_json"]),
        }

    def list_all_saved_groups(self) -> dict[str, Any]:
        with self._connect() as conn:
            rows = conn.execute("SELECT scope, groups_json, updated_at FROM saved_groups").fetchall()
        return {
            row["scope"]: {
                "updated_at": row["updated_at"],
                "groups": json.loads(row["groups_json"]),
            }
            for row in rows
        }

    def clear_saved_groups(self, class_group: str | None = None) -> None:
        scope = self._normalize_scope(class_group)
        with self._connect() as conn:
            conn.execute(self._sql("DELETE FROM saved_groups WHERE scope = ?"), (scope,))

    # --- Còpia de seguretat i restauració completa ---
    def export_backup(self) -> dict[str, Any]:
        return {
            "version": 1,
            "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "config": self.get_session_config(),
            "submissions": self.list_submissions(),
            "saved_groups": self.list_all_saved_groups(),
        }

    def restore_backup(self, payload: dict[str, Any], replace_existing: bool = False) -> dict[str, Any]:
        submissions = payload.get("submissions", [])
        saved_groups_map = payload.get("saved_groups", {})
        config = payload.get("config", {})

        if not isinstance(submissions, list):
            raise ValueError("Format de còpia invàlid: falta la llista 'submissions'.")

        with self._connect() as conn:
            if replace_existing:
                conn.execute("DELETE FROM submissions")
                conn.execute("DELETE FROM saved_groups")

            if isinstance(config, dict):
                if config.get("access_code"):
                    conn.execute(
                        self._sql(
                            """
                            INSERT INTO settings (key, value) VALUES ('access_code', ?)
                            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                            """
                        ),
                        (str(config["access_code"]).strip(),),
                    )
                if "is_open" in config:
                    conn.execute(
                        self._sql(
                            """
                            INSERT INTO settings (key, value) VALUES ('is_open', ?)
                            ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                            """
                        ),
                        ("1" if config["is_open"] else "0",),
                    )

        imported_count = 0
        for item in submissions:
            if not isinstance(item, dict) or "student_name" not in item or "sums" not in item:
                continue
            results = {
                "sums": item["sums"],
                "total_score": item["total_score"],
                "total_occupancy": item["total_occupancy"],
                "total_occupancy_pct": item["total_occupancy_pct"],
                "predominant_color": item["predominant_color"],
                "secondary_color": item["secondary_color"],
                "tied_top_colors": item.get("tied_top_colors", [item["predominant_color"]]),
                "predominant_profile": item["predominant_profile"],
                "secondary_profile": item["secondary_profile"],
                "colors": item["colors"],
            }
            self.save_submission(
                student_name=item["student_name"],
                class_group=item.get("class_group", ""),
                answers=item.get("answers", {}),
                results=results,
                created_at=item.get("created_at"),
            )
            imported_count += 1

        restored_scopes = 0
        if isinstance(saved_groups_map, dict):
            for scope, entry in saved_groups_map.items():
                if isinstance(entry, dict) and isinstance(entry.get("groups"), list):
                    raw_group = "" if scope == ALL_GROUPS_SCOPE else scope
                    self.save_groups(entry["groups"], class_group=raw_group)
                    restored_scopes += 1

        return {"imported_submissions": imported_count, "restored_group_sets": restored_scopes}

    @staticmethod
    def _row_to_dict(row: Any) -> dict[str, Any]:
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
