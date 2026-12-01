import hashlib
import os
import sqlite3
import tempfile
from pathlib import Path


MAX_UPLOAD_BYTES = 50 * 1024 * 1024
SQLITE_HEADER = b"SQLite format 3\x00"


def save_uploaded_database(data: bytes, filename: str) -> tuple[str, Path]:
    """Validate an uploaded SQLite file and save it to a temporary read-only source."""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".db", ".sqlite", ".sqlite3"}:
        raise ValueError("Upload a SQLite database file ending in .db, .sqlite, or .sqlite3.")
    if not data:
        raise ValueError("The uploaded database file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("The database file exceeds the 50 MB upload limit.")
    if not data.startswith(SQLITE_HEADER):
        raise ValueError("This file does not have a valid SQLite database header.")

    digest = hashlib.sha256(data).hexdigest()
    fd, temp_name = tempfile.mkstemp(prefix="querypilot-", suffix=".sqlite")
    path = Path(temp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        uri = path.resolve().as_uri() + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as conn:
            check = conn.execute("PRAGMA quick_check").fetchone()
            if not check or check[0] != "ok":
                raise ValueError("SQLite reported that this database is corrupt or incomplete.")
            objects = conn.execute("""
                SELECT COUNT(*) FROM sqlite_master
                WHERE type IN ('table', 'view')
                  AND name NOT LIKE 'sqlite_%'
            """).fetchone()[0]
            if objects == 0:
                raise ValueError("This database has no user tables or views.")
        return digest, path
    except sqlite3.DatabaseError as exc:
        path.unlink(missing_ok=True)
        raise ValueError(f"SQLite could not open this database: {exc}") from exc
    except Exception:
        path.unlink(missing_ok=True)
        raise


def remove_uploaded_database(path: str | Path | None) -> None:
    """Remove a previously uploaded temporary database file."""
    if path:
        Path(path).unlink(missing_ok=True)
