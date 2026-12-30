from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4


class Storage:
    def __init__(self, data_dir: str | Path | None = None):
        self.data_dir = Path(data_dir or os.getenv("CIO_DATA_DIR", "data"))
        self.upload_dir = self.data_dir / "uploads"
        self.output_dir = self.data_dir / "outputs"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "cio_fusion.db"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _init_db(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS files (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'source',
                    size INTEGER NOT NULL,
                    sha256 TEXT NOT NULL,
                    path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'uploaded',
                    analysis TEXT
                );
                CREATE TABLE IF NOT EXISTS validations (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    file_ids TEXT NOT NULL,
                    anomalies TEXT NOT NULL,
                    can_fuse INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS fusions (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    school_year TEXT NOT NULL,
                    trimestre INTEGER NOT NULL,
                    file_ids TEXT NOT NULL,
                    status TEXT NOT NULL,
                    output_path TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    summary TEXT NOT NULL
                );
                """
            )

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    def add_file(self, filename: str, role: str, size: int, sha256: str, path: Path) -> dict:
        file_id = uuid4().hex
        duplicate = self.find_duplicate(sha256, role)
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO files (id, filename, role, size, sha256, path, created_at, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (file_id, filename, role, size, sha256, str(path), self._now(), "duplicate" if duplicate else "uploaded"),
            )
        return self.get_file(file_id) | {"duplicate_of": duplicate["id"] if duplicate else None}

    def find_duplicate(self, sha256: str, role: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM files WHERE sha256 = ? AND role = ? LIMIT 1",
                (sha256, role),
            ).fetchone()
        return self._file_from_row(row) if row else None

    @staticmethod
    def _file_from_row(row: sqlite3.Row) -> dict:
        result = dict(row)
        result["analysis"] = json.loads(result["analysis"]) if result.get("analysis") else None
        return result

    def get_file(self, file_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
        return self._file_from_row(row) if row else None

    def list_files(self, role: str | None = None) -> list[dict]:
        query = "SELECT * FROM files"
        params: tuple = ()
        if role:
            query += " WHERE role = ?"
            params = (role,)
        query += " ORDER BY created_at DESC"
        with self._connect() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._file_from_row(row) for row in rows]

    def delete_file(self, file_id: str) -> bool:
        file = self.get_file(file_id)
        if not file:
            return False
        with self._connect() as connection:
            connection.execute("DELETE FROM files WHERE id = ?", (file_id,))
        path = Path(file["path"])
        if path.exists():
            path.unlink()
        return True

    def update_file(self, file_id: str, **fields) -> None:
        allowed = {"status", "analysis", "path", "size", "sha256", "role"}
        updates = {key: value for key, value in fields.items() if key in allowed}
        if not updates:
            return
        if "analysis" in updates:
            updates["analysis"] = json.dumps(updates["analysis"], ensure_ascii=False)
        assignments = ", ".join(f"{key} = ?" for key in updates)
        with self._connect() as connection:
            connection.execute(
                f"UPDATE files SET {assignments} WHERE id = ?",
                (*updates.values(), file_id),
            )

    def save_validation(self, file_ids: list[str], anomalies: list[dict], can_fuse: bool) -> str:
        validation_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO validations (id, created_at, file_ids, anomalies, can_fuse) VALUES (?, ?, ?, ?, ?)",
                (validation_id, self._now(), json.dumps(file_ids), json.dumps(anomalies, ensure_ascii=False), int(can_fuse)),
            )
        return validation_id

    def save_fusion(
        self,
        school_year: str,
        trimestre: int,
        file_ids: list[str],
        output_path: Path,
        filename: str,
        summary: dict,
        status: str = "generated",
    ) -> str:
        fusion_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO fusions (id, created_at, school_year, trimestre, file_ids, status, output_path, filename, summary) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    fusion_id,
                    self._now(),
                    school_year,
                    trimestre,
                    json.dumps(file_ids),
                    status,
                    str(output_path),
                    filename,
                    json.dumps(summary, ensure_ascii=False),
                ),
            )
        return fusion_id

    def get_fusion(self, fusion_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM fusions WHERE id = ?", (fusion_id,)).fetchone()
        if not row:
            return None
        result = dict(row)
        result["file_ids"] = json.loads(result["file_ids"])
        result["summary"] = json.loads(result["summary"])
        return result

    def list_fusions(self) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM fusions WHERE status = 'generated' ORDER BY created_at DESC").fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["file_ids"] = json.loads(item["file_ids"])
            item["summary"] = json.loads(item["summary"])
            result.append(item)
        return result
