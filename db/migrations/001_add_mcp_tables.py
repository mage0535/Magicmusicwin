import sqlite3
from pathlib import Path


def migrate(db_path: str) -> None:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mcp_configs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL UNIQUE,
            description TEXT    NOT NULL DEFAULT '',
            transport_type TEXT NOT NULL DEFAULT 'stdio',
            command     TEXT    NOT NULL DEFAULT '',
            args        TEXT    NOT NULL DEFAULT '[]',
            url         TEXT    NOT NULL DEFAULT '',
            headers     TEXT    NOT NULL DEFAULT '{}',
            env_vars    TEXT    NOT NULL DEFAULT '{}',
            is_default  INTEGER NOT NULL DEFAULT 0,
            enabled     INTEGER NOT NULL DEFAULT 1,
            created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        )
    """)

    conn.commit()
    conn.close()
    print("MCP 表创建成功")


if __name__ == "__main__":
    db_dir = Path(__file__).resolve().parent.parent.parent / "data"
    db_dir.mkdir(parents=True, exist_ok=True)
    db_path = str(db_dir / "magicmusic.db")
    migrate(db_path)
