import sqlite3
from pathlib import Path


def get_schema(db_path: Path) -> str:
    """Read table definitions from the live SQLite database."""
    with sqlite3.connect(db_path) as conn:
        tables = conn.execute("""
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()

    return "\n\n".join(
        f"-- {name}\n{definition};" for name, definition in tables
    )
