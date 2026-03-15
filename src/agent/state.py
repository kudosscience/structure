import sqlite3
from pathlib import Path


class AgentState:
    def __init__(self, db_path: str):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.execute(
            """
            create table if not exists file_state(
                path text not null,
                content_hash text not null,
                size_bytes integer not null,
                last_modified real not null,
                document_id text,
                finalized integer not null default 0,
                primary key(path, content_hash)
            )
            """
        )
        self.conn.commit()

    def is_finalized(self, path: str, content_hash: str) -> bool:
        row = self.conn.execute(
            "select finalized from file_state where path = ? and content_hash = ?",
            (path, content_hash),
        ).fetchone()
        return bool(row and row[0] == 1)

    def save_registration(self, path: str, content_hash: str, size_bytes: int, last_modified: float, document_id: str):
        self.conn.execute(
            """
            insert or replace into file_state(path, content_hash, size_bytes, last_modified, document_id, finalized)
            values(?, ?, ?, ?, ?, coalesce((select finalized from file_state where path=? and content_hash=?), 0))
            """,
            (path, content_hash, size_bytes, last_modified, document_id, path, content_hash),
        )
        self.conn.commit()

    def mark_finalized(self, path: str, content_hash: str):
        self.conn.execute(
            "update file_state set finalized = 1 where path = ? and content_hash = ?",
            (path, content_hash),
        )
        self.conn.commit()
