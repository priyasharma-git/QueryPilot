import sqlite3
from pathlib import Path


def initialize_database(db_path: Path) -> None:
    """Create and seed the demo database on first launch."""
    with sqlite3.connect(db_path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            location TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            department_id INTEGER NOT NULL REFERENCES departments(id),
            salary INTEGER NOT NULL,
            hire_date TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department_id INTEGER NOT NULL REFERENCES departments(id),
            status TEXT NOT NULL,
            budget INTEGER NOT NULL,
            lead_employee_id INTEGER REFERENCES employees(id)
        );
        CREATE TABLE IF NOT EXISTS query_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            sql TEXT NOT NULL,
            explanation TEXT,
            status TEXT NOT NULL DEFAULT 'ready',
            is_saved INTEGER NOT NULL DEFAULT 0,
            database_key TEXT NOT NULL DEFAULT 'sample',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(query_history)")}
        if "database_key" not in columns:
            conn.execute("ALTER TABLE query_history ADD COLUMN database_key TEXT NOT NULL DEFAULT 'sample'")
        if conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0] == 0:
            conn.executemany("INSERT INTO departments VALUES (?, ?, ?)", [
                (1, "Engineering", "Bengaluru"),
                (2, "People & Culture", "Gurugram"),
                (3, "Finance", "Mumbai"),
                (4, "Product", "Bengaluru"),
            ])
            conn.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?, ?)", [
                (1, "Aarav Mehta", "aarav@example.com", 1, 1450000, "2022-04-11"),
                (2, "Isha Kapoor", "isha@example.com", 1, 1320000, "2023-01-16"),
                (3, "Kabir Rao", "kabir@example.com", 4, 1280000, "2021-09-06"),
                (4, "Mira Shah", "mira@example.com", 2, 920000, "2023-06-19"),
                (5, "Dev Malhotra", "dev@example.com", 3, 1180000, "2020-11-02"),
                (6, "Ananya Iyer", "ananya@example.com", 1, 1510000, "2020-02-24"),
                (7, "Rohan Das", "rohan@example.com", 4, 1100000, "2024-03-04"),
                (8, "Sara Khan", "sara@example.com", 3, 1250000, "2022-08-15"),
            ])
            conn.executemany("INSERT INTO projects VALUES (?, ?, ?, ?, ?, ?)", [
                (1, "Customer Portal", 1, "Active", 850000, 1),
                (2, "Data Platform", 1, "Active", 1250000, 6),
                (3, "Hiring Refresh", 2, "Completed", 180000, 4),
                (4, "Billing Modernisation", 3, "Planning", 640000, 5),
                (5, "Mobile Experience", 4, "Active", 720000, 3),
            ])


def record_query(db_path: Path, question: str, sql: str, explanation: str, status: str = "ready", database_key: str = "sample") -> int:
    """Persist a generated query and return its history ID."""
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO query_history (question, sql, explanation, status, database_key) VALUES (?, ?, ?, ?, ?)",
            (question, sql, explanation, status, database_key),
        )
        return int(cursor.lastrowid)


def list_queries(db_path: Path, saved_only: bool = False, limit: int = 30, database_key: str = "sample") -> list[dict]:
    """Return recent history, or saved queries, newest first."""
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        if saved_only:
            rows = conn.execute(
                "SELECT * FROM query_history WHERE is_saved = 1 AND database_key = ? ORDER BY created_at DESC, id DESC LIMIT ?",
                (database_key, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM query_history WHERE database_key = ? ORDER BY created_at DESC, id DESC LIMIT ?",
                (database_key, limit),
            ).fetchall()
        return [dict(row) for row in rows]


def set_query_saved(db_path: Path, query_id: int, saved: bool, database_key: str = "sample") -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            "UPDATE query_history SET is_saved = ? WHERE id = ? AND database_key = ?",
            (int(saved), query_id, database_key),
        )


def delete_query(db_path: Path, query_id: int, database_key: str = "sample") -> None:
    with sqlite3.connect(db_path) as conn:
        conn.execute("DELETE FROM query_history WHERE id = ? AND database_key = ?", (query_id, database_key))
