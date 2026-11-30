import json
import os

from openai import OpenAI


def _client() -> OpenAI:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing. Add it to your .env file and restart the app."
        )
    return OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )


def _request_sql(messages: list[dict]) -> tuple[str, str]:
    response = _client().chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.1,
        messages=messages,
    )
    content = response.choices[0].message.content or "{}"
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ValueError("The model returned an invalid response. Please try again.") from exc

    sql = str(payload.get("sql", "")).strip()
    explanation = str(payload.get("explanation", "")).strip()
    if not sql:
        raise ValueError("The model did not return a SQL query. Please try again.")
    return sql, explanation


SYSTEM_PROMPT = (
    "You translate natural-language questions into SQLite SQL. "
    "Return only a JSON object with keys 'sql' and 'explanation'. "
    "The sql value must be exactly one read-only SELECT statement, "
    "using SQLite syntax. Never generate INSERT, UPDATE, DELETE, "
    "DDL, PRAGMA, ATTACH, or multiple statements. Use only tables "
    "and columns in the supplied schema. Do not use markdown fences."
)


def generate_sql(question: str, schema: str) -> tuple[str, str]:
    """Generate a SQLite SELECT query from a natural-language question."""
    return _request_sql([
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Database schema:\n{schema}\n\nQuestion: {question}",
        },
    ])


def correct_sql(question: str, schema: str, invalid_sql: str, error: str) -> tuple[str, str]:
    """Ask the model to fix a query rejected by SQLite."""
    return _request_sql([
        {
            "role": "system",
            "content": SYSTEM_PROMPT + " Fix the supplied query based on the SQLite error. "
            "Return a complete corrected query, not a patch.",
        },
        {
            "role": "user",
            "content": (
                f"Database schema:\n{schema}\n\nOriginal question: {question}"
                f"\n\nSQL that failed:\n{invalid_sql}\n\nSQLite error:\n{error}"
                "\n\nReturn corrected SQL and a concise explanation."
            ),
        },
    ])
