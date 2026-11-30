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
        """)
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
