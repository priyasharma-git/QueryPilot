import sqlite3
from pathlib import Path


def get_schema(db_path: Path) -> str:
    """Read table and view definitions, including declared relationships."""
    with sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True) as conn:
        objects = conn.execute("""
            SELECT type, name, sql
            FROM sqlite_master
            WHERE type IN ('table', 'view')
              AND name NOT LIKE 'sqlite_%'
              AND sql IS NOT NULL
            ORDER BY type, name
        """).fetchall()

        sections = []
        for object_type, name, definition in objects:
            section = f"-- {object_type.upper()}: {name}\n{definition};"
            if object_type == "table":
                foreign_keys = conn.execute(
                    f'PRAGMA foreign_key_list("{name.replace(chr(34), chr(34) * 2)}")'
                ).fetchall()
                if foreign_keys:
                    relationships = [
                        f"-- FOREIGN KEY: {name}.{row[3]} -> {row[2]}.{row[4]}"
                        for row in foreign_keys
                    ]
                    section += "\n" + "\n".join(relationships)
            sections.append(section)

    return "\n\n".join(sections)


def get_table_names(db_path: Path) -> list[str]:
    """Return user-defined tables and views for display in the UI."""
    with sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True) as conn:
        rows = conn.execute("""
            SELECT name FROM sqlite_master
            WHERE type IN ('table', 'view')
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()
    return [row[0] for row in rows]
