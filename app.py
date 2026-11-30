import os
import re
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st
from openai import OpenAI

DB_PATH = Path(__file__).with_name("querypilot.db")
EXAMPLES = [
    "List all employees with their department names.",
    "Which projects are currently active, and who manages them?",
    "Show the number of employees in each department.",
    "Which employees are assigned to more than one project?",
]

st.set_page_config(page_title="QueryPilot", page_icon="⌘", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: #0b1020; color: #e8edf7; }
    [data-testid="stHeader"] { background: rgba(11,16,32,0); }
    [data-testid="stSidebar"] { background: #10182b; border-right: 1px solid #26324a; }
    .hero { padding: 1.1rem 0 1.3rem; }
    .eyebrow { color: #7c9cff; font: 500 0.78rem 'DM Mono', monospace; letter-spacing: .12em; text-transform: uppercase; }
    .hero h1 { color: #f4f7ff; font-size: 2.55rem; letter-spacing: -.055em; margin: .25rem 0 0; }
    .hero p { color: #9eacc4; font-size: 1.02rem; margin-top: .35rem; }
    .panel { background: #111a2e; border: 1px solid #263550; border-radius: 14px; padding: 1rem 1.15rem; }
    .muted { color: #93a3bd; font-size: .88rem; }
    .stTextArea textarea { background: #111a2e !important; border: 1px solid #344563 !important; color: #f4f7ff !important; border-radius: 10px !important; }
    .stButton button[kind="primary"] { background: #6d8cff; border: 0; color: #081126; font-weight: 700; border-radius: 9px; }
    .stButton button { border-radius: 9px; }
    code, pre { font-family: 'DM Mono', monospace !important; }
    [data-testid="stDataFrame"] { border: 1px solid #263550; border-radius: 10px; overflow: hidden; }
    hr { border-color: #263550; }
    h2, h3 { color: #eaf0ff; }
</style>
""", unsafe_allow_html=True)


def initialize_database():
    """Create a small, deterministic demo database on first launch."""
    with sqlite3.connect(DB_PATH) as conn:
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


def get_schema():
    with sqlite3.connect(DB_PATH) as conn:
        tables = conn.execute("""
            SELECT name, sql FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """).fetchall()
    return "\n\n".join(f"-- {name}\n{definition};" for name, definition in tables)


def generate_sql(question, schema):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file and restart the app.")

    client = OpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    response = client.chat.completions.create(
        model=model,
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
        response_format={"type": "json_object"},
    )
    import json
    payload = json.loads(response.choices[0].message.content or "{}")
    sql = str(payload.get("sql", "")).strip()
    explanation = str(payload.get("explanation", "")).strip()
    return sql, explanation


def execute_read_only(sql):
    """Execute one SELECT while SQLite's authorizer blocks every write operation."""
    if not sql or not re.match(r"^(SELECT|WITH)\b", sql, flags=re.IGNORECASE):
        raise ValueError("Only a single SELECT query is allowed.")

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row

    denied_actions = {
        sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
        sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_CREATE_TABLE,
        sqlite3.SQLITE_CREATE_TEMP_INDEX, sqlite3.SQLITE_CREATE_TEMP_TABLE,
        sqlite3.SQLITE_CREATE_TEMP_TRIGGER, sqlite3.SQLITE_CREATE_TEMP_VIEW,
        sqlite3.SQLITE_CREATE_TRIGGER, sqlite3.SQLITE_CREATE_VIEW,
        sqlite3.SQLITE_DROP_INDEX, sqlite3.SQLITE_DROP_TABLE,
        sqlite3.SQLITE_DROP_TEMP_INDEX, sqlite3.SQLITE_DROP_TEMP_TABLE,
        sqlite3.SQLITE_DROP_TEMP_TRIGGER, sqlite3.SQLITE_DROP_TEMP_VIEW,
        sqlite3.SQLITE_DROP_TRIGGER, sqlite3.SQLITE_DROP_VIEW,
        sqlite3.SQLITE_ALTER_TABLE, sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH,
        sqlite3.SQLITE_PRAGMA, sqlite3.SQLITE_TRANSACTION,
        sqlite3.SQLITE_SAVEPOINT, sqlite3.SQLITE_ANALYZE,
        sqlite3.SQLITE_REINDEX,
    }

    def authorize(action, arg1, arg2, database, trigger):
        if action in denied_actions:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_FUNCTION and (arg2 or arg1 or "").lower() == "load_extension":
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    try:
        conn.set_authorizer(authorize)
        cursor = conn.execute(sql)  # sqlite3 rejects multiple statements here
        if cursor.description is None:
            raise ValueError("The query did not return a result set. Use a SELECT query.")
        rows = cursor.fetchall()
        columns = [item[0] for item in cursor.description]
        return pd.DataFrame([tuple(row) for row in rows], columns=columns)
    except sqlite3.DatabaseError as exc:
        message = str(exc)
        if "not authorized" in message.lower():
            raise ValueError("This query attempted an operation that is not read-only. Only SELECT queries are allowed.") from exc
        if "one statement" in message.lower() or "multiple" in message.lower():
            raise ValueError("Only one SQL statement can be executed at a time.") from exc
        raise ValueError(f"SQLite could not run this query: {message}") from exc
    finally:
        conn.close()


initialize_database()

st.markdown("""
<div class="hero">
  <div class="eyebrow">Your database, in plain English</div>
  <h1>⌘ QueryPilot</h1>
  <p>Ask questions. Get SQL. Explore data.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### QueryPilot")
    st.markdown('<p class="muted">A lightweight natural-language interface for your data.</p>', unsafe_allow_html=True)
    st.divider()
    st.markdown("**Sample database**")
    st.caption("SQLite · 3 tables · read-only queries")
    st.markdown("**Tables**")
    st.code("employees\\ndepartments\\nprojects", language="text")
    st.divider()
    st.markdown("**Try asking**")
    for example in EXAMPLES:
        if st.button(example, key=f"example_{EXAMPLES.index(example)}", use_container_width=True):
            st.session_state.question = example

schema = get_schema()
st.markdown("### What would you like to know?")
question = st.text_area(
    "Ask a question about your data",
    key="question",
    placeholder="e.g. Which department has the highest average salary?",
    height=105,
    label_visibility="collapsed",
)

col1, col2 = st.columns([1, 5])
with col1:
    generate_clicked = st.button("Generate SQL  →", type="primary", use_container_width=True)
with col2:
    st.markdown('<p class="muted" style="padding-top:.55rem">Your question is translated using the live database schema.</p>', unsafe_allow_html=True)

if generate_clicked:
    if not question.strip():
        st.warning("Enter a question first.")
    else:
        with st.spinner("Reading schema and generating SQL…"):
            try:
                sql, explanation = generate_sql(question.strip(), schema)
                st.session_state.generated_sql = sql
                st.session_state.explanation = explanation
                st.session_state.generated_for = question.strip()
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"Could not generate SQL. Check your API key, model and endpoint, then try again. Details: {exc}")

if st.session_state.get("generated_sql"):
    st.divider()
    st.markdown("### Generated query")
    st.code(st.session_state.generated_sql, language="sql")
    if st.session_state.get("explanation"):
        st.markdown(f'<div class="panel"><span class="eyebrow">Query explanation</span><p style="margin:.45rem 0 0">{st.session_state.explanation}</p></div>', unsafe_allow_html=True)
    st.write("")
    if st.button("▶  Execute query", type="primary"):
        try:
            with st.spinner("Running read-only query…"):
                result = execute_read_only(st.session_state.generated_sql)
            st.session_state.query_result = result
            st.session_state.query_error = None
        except ValueError as exc:
            st.session_state.query_error = str(exc)
            st.session_state.query_result = None
        except Exception as exc:
            st.session_state.query_error = f"Unexpected execution error: {exc}"
            st.session_state.query_result = None

if st.session_state.get("query_error"):
    st.error(st.session_state.query_error)

if st.session_state.get("query_result") is not None:
    result = st.session_state.query_result
    st.markdown("### Results")
    st.caption(f"{len(result):,} row(s) returned")
    st.dataframe(result, use_container_width=True, hide_index=True)
