import re
import sqlite3
from pathlib import Path

import pandas as pd


DENIED_ACTIONS = {
    sqlite3.SQLITE_INSERT,
    sqlite3.SQLITE_UPDATE,
    sqlite3.SQLITE_DELETE,
    sqlite3.SQLITE_CREATE_INDEX,
    sqlite3.SQLITE_CREATE_TABLE,
    sqlite3.SQLITE_CREATE_TEMP_INDEX,
    sqlite3.SQLITE_CREATE_TEMP_TABLE,
    sqlite3.SQLITE_CREATE_TEMP_TRIGGER,
    sqlite3.SQLITE_CREATE_TEMP_VIEW,
    sqlite3.SQLITE_CREATE_TRIGGER,
    sqlite3.SQLITE_CREATE_VIEW,
    sqlite3.SQLITE_DROP_INDEX,
    sqlite3.SQLITE_DROP_TABLE,
    sqlite3.SQLITE_DROP_TEMP_INDEX,
    sqlite3.SQLITE_DROP_TEMP_TABLE,
    sqlite3.SQLITE_DROP_TEMP_TRIGGER,
    sqlite3.SQLITE_DROP_TEMP_VIEW,
    sqlite3.SQLITE_DROP_TRIGGER,
    sqlite3.SQLITE_DROP_VIEW,
    sqlite3.SQLITE_ALTER_TABLE,
    sqlite3.SQLITE_ATTACH,
    sqlite3.SQLITE_DETACH,
    sqlite3.SQLITE_PRAGMA,
    sqlite3.SQLITE_TRANSACTION,
    sqlite3.SQLITE_SAVEPOINT,
    sqlite3.SQLITE_ANALYZE,
    sqlite3.SQLITE_REINDEX,
}


def execute_read_only(sql: str, db_path: Path) -> pd.DataFrame:
    """Run one read-only query against SQLite and return its rows."""
    if not sql or not re.match(r"^(SELECT|WITH)\b", sql, flags=re.IGNORECASE):
        raise ValueError("Only a single SELECT query is allowed.")

    connection = sqlite3.connect(Path(db_path).resolve().as_uri() + "?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row

    def authorize(action, arg1, arg2, database, trigger):
        if action in DENIED_ACTIONS:
            return sqlite3.SQLITE_DENY
        function_name = (arg2 or arg1 or "").lower()
        if action == sqlite3.SQLITE_FUNCTION and function_name == "load_extension":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    try:
        connection.set_authorizer(authorize)
        cursor = connection.execute(sql)
        if cursor.description is None:
            raise ValueError("The query did not return results. Use a SELECT query.")
        rows = cursor.fetchall()
        columns = [column[0] for column in cursor.description]
        return pd.DataFrame([tuple(row) for row in rows], columns=columns)
    except sqlite3.DatabaseError as exc:
        message = str(exc)
        if "not authorized" in message.lower():
            raise ValueError(
                "This query attempted an operation that is not read-only. "
                "Only SELECT queries are allowed."
            ) from exc
        if "one statement" in message.lower() or "multiple" in message.lower():
            raise ValueError("Only one SQL statement can be executed at a time.") from exc
        raise ValueError(f"SQLite could not run this query: {message}") from exc
    finally:
        connection.close()
