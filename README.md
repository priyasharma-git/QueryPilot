# QueryPilot

**Ask questions. Get SQL. Explore data.**

QueryPilot is a small Streamlit app that turns plain-English questions into SQLite queries, explains the SQL, validates it, and lets you run it against either the sample database or your own uploaded SQLite database.

## Features

- Creates a sample SQLite database with `employees`, `departments`, and `projects` tables on first launch, or lets you upload a `.db`, `.sqlite`, or `.sqlite3` file (up to 50 MB).
- Reads tables, views, and declared foreign-key relationships from the selected database and supplies the schema to an OpenAI-compatible LLM.
- Validates uploaded SQLite files and opens them read-only; uploaded files are kept separate from QueryPilot's own query-history database.
- Generates a SQLite SELECT query and a short natural-language explanation.
- Validates generated SQL against SQLite before execution.
- Uses a bounded self-correction loop: if SQLite reports a syntax or schema error, the LLM gets the error and can try to fix the query up to two times.
- Shows the final SQL for review before execution; failed validation prevents execution.
- Opens the database in read-only mode and uses SQLite's authorizer to block write and schema-changing operations.
- Persists query history in SQLite and lets you restore recent queries, save favourites, and delete history entries.
- Renders query results in a Pandas dataframe.

## Project structure

```text
QueryPilot/
├── app.py                  # Streamlit UI and application flow
├── core/
│   ├── __init__.py
│   ├── database.py         # Demo database and query history persistence
│   ├── db_manager.py       # Uploaded SQLite validation and temporary-file handling
│   ├── schema.py           # Live schema extraction
│   ├── llm.py              # SQL generation and correction requests
│   └── sql_validator.py    # Read-only SQL validation and execution
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Quick start

Requires Python 3.9 or newer.

1. Clone the repository and enter the project directory.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate with `.venv\\Scripts\\activate`.

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create your local environment file:

   ```bash
   cp .env.example .env
   ```

   Set `OPENAI_API_KEY` in `.env`. For an OpenAI-compatible provider, set `OPENAI_BASE_URL` and `OPENAI_MODEL` to the provider's endpoint and model.

5. Start the app:

   ```bash
   streamlit run app.py
   ```

The app-owned SQLite database file (`querypilot.db`) is created automatically in the project directory. It stores the sample data and query history. Uploaded databases are stored separately in temporary files and are not modified by QueryPilot.

## Configuration

| Variable | Required | Description |
|---|---|---|
| `OPENAI_API_KEY` | Yes | API key for your LLM provider |
| `OPENAI_BASE_URL` | No | Custom OpenAI-compatible API base URL |
| `OPENAI_MODEL` | No | Model name; defaults to `gpt-4o-mini` |

Never commit your real `.env` file or API key.

## Example questions

- List all employees with their department names.
- Which projects are currently active, and who manages them?
- Show the number of employees in each department.
- Which employees are assigned to more than one project?

## Safety note

This is a local portfolio demo, not a production SQL execution service. Uploaded databases are limited to 50 MB and must pass SQLite integrity and schema checks. The app accepts a single SELECT/read-only statement, opens SQLite in read-only mode, and applies a SQLite authorizer as a second guard. Generated SQL is validated before it can be executed through the UI. Review the SQL yourself, and do not point this demo at sensitive or production databases.

## Stack

Python · Streamlit · SQLite · Pandas · OpenAI-compatible API
