import json
import os

from openai import OpenAI


def generate_sql(question: str, schema: str) -> tuple[str, str]:
    """Ask an OpenAI-compatible chat model for a SQLite SELECT query."""
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is missing. Add it to your .env file and restart the app."
        )

    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
    response = client.chat.completions.create(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0.1,
        messages=[
            {
                "role": "system",
                "content": (
                    "You translate natural-language questions into SQLite SQL. "
                    "Return only a JSON object with keys 'sql' and 'explanation'. "
                    "The sql value must be exactly one read-only SELECT statement, "
                    "using SQLite syntax. Never generate INSERT, UPDATE, DELETE, "
                    "DDL, PRAGMA, ATTACH, or multiple statements. Use only tables "
                    "and columns in the supplied schema. Do not use markdown fences."
                ),
            },
            {
                "role": "user",
                "content": f"Database schema:\n{schema}\n\nQuestion: {question}",
            },
        ],
    )

    payload = json.loads(response.choices[0].message.content or "{}")
    sql = str(payload.get("sql", "")).strip()
    explanation = str(payload.get("explanation", "")).strip()
    if not sql:
        raise ValueError("The model did not return a SQL query. Please try again.")
    return sql, explanation
