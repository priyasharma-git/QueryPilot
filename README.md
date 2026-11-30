# QueryPilot

**Ask questions. Get SQL. Explore data.**

QueryPilot is a small Streamlit app that turns plain-English questions into SQLite queries, explains the SQL, and lets you run it against a sample company database.

## Features

- Creates a sample SQLite database with `employees`, `departments`, and `projects` tables on first launch.
- Reads the schema directly from SQLite.
- Uses an OpenAI-compatible chat completions API to generate a SQLite SELECT query and a short explanation.
- Displays SQL before execution and renders results in a Pandas dataframe.
- Runs against a read-only database connection and uses SQLite's authorizer to block write and schema-changing operations.
- Includes example questions to try immediately.

## Project structure

```text
QueryPilot/
├── app.py                  # Streamlit UI and application flow
├── core/
│   ├── __init__.py
│   ├── database.py         # SQLite setup and sample data
│   ├── schema.py           # Live schema extraction
│   ├── llm.py              # LLM API and SQL generation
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

The SQLite database file (`querypilot.db`) is created automatically in the project directory the first time the app starts.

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

The app is a local demo, not a production SQL execution service. It accepts only a single `SELECT`/read-only statement, opens SQLite in read-only mode, and applies a SQLite authorizer as a second guard. Review generated SQL before executing it. Do not point this demo at sensitive or production databases.

## Stack

Python · Streamlit · SQLite · Pandas · OpenAI-compatible API
