# Text-to-SQL Data Analyst

A read-only, self-correcting Text-to-SQL data analyst built with **LangGraph**, **sqlglot**, **MySQL**, **Plotly**, and **Streamlit**.

It translates natural-language business questions into validated MySQL `SELECT` queries, enforces strict AST-level and database-level guardrails, automatically retries failed queries in a bounded loop, and presents grounded answers alongside interactive charts and data tables.

---

## Key Features

- **Bounded Self-Correcting Agent (LangGraph)**: Generates structured SQL plans (`SQLPlan`), executes queries, and feeds syntax/schema/guardrail errors back to the LLM for up to `MAX_RETRIES` (default `3`) attempts.
- **AST-Level SQL Guardrail (`sqlglot`)**: Parses every generated query into a MySQL AST before execution to enforce:
  - Single-statement `SELECT` queries only (blocks multi-statement injections, `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `GRANT`, `INTO OUTFILE`, etc.).
  - PII & sensitive column blocking across queries and subqueries (`email`, `phone`, `password`, `password_hash`, `ssn`, `credit_card`, `api_key`).
  - Automatic `LIMIT` injection and clamping (default `MAX_ROWS=100`).
- **Database-Level Isolation & Timeouts**: Uses a dedicated read-only MySQL account (`SELECT`-only) and enforces both PyMySQL socket `read_timeout` and MySQL/MariaDB session execution timeouts (`QUERY_TIMEOUT_MS`, default `5000` ms).
- **Schema-Aware Refusals**: Detects questions that cannot be answered from the available database schema and refuses cleanly instead of hallucinating tables or columns.
- **Interactive Streamlit UI**: Chat interface with conversation history, grounded natural-language summaries, auto-generated dark-themed Plotly charts (`bar`, `line`, `scatter`), tabular results, and an expandable SQL viewer.
- **Swappable LLM Providers**: Supports **OpenRouter** (`langchain-openai`) and **Google Gemini** (`langchain-google-genai`) via environment configuration.
- **Built-in Testing & Golden-Set Evaluation**: Includes `pytest` unit tests for the SQL guardrail and a 40-question evaluation suite (`eval/run_eval.py`) covering aggregations, joins, unanswerable questions, and adversarial prompts.

---

## Architecture

```text
User Question
      │
      ▼
[1. Schema Inspector] (src/db.py)
      │  Runs SHOW TABLES, SHOW CREATE TABLE, and 3 sample rows per table
      ▼
[2. generate_sql] (src/agent.py)
      │  LLM outputs structured SQLPlan {reasoning, sql_query, chart_type, cannot_answer_reason}
      ▼
[3. validate_and_run] (src/guardrail.py + src/db.py)
      │  ├── Refusal (cannot_answer_reason set) ──────────────────────┐
      │  ├── sqlglot AST validation (SELECT-only, no PII, LIMIT 100)  │
      │  └── Execute on read-only MySQL with timeout                  │
      │                                                               │
      ├──► Error & attempts < MAX_RETRIES ──► Loop back to [2. generate_sql] with error feedback
      │                                                               │
      ▼                                                               ▼
[4. synthesize] (src/agent.py)
      │  Generates business summary grounded in returned rows (up to 50 rows preview)
      ▼
[5. Streamlit UI & Charts] (app.py + src/charts.py)
         Renders answer + Plotly chart + DataFrame + expandable SQL
```

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Runtime & Packaging** | Python 3.14+, `uv` | Dependency management and virtual environment |
| **Agent Orchestration** | `langgraph`, `pydantic` | Stateful bounded retry graph and structured LLM outputs |
| **LLM Integrations** | `langchain-openai`, `langchain-google-genai` | OpenRouter and Google Gemini support |
| **SQL Guardrail** | `sqlglot` (`dialect="mysql"`) | AST parsing, statement/PII blocking, `LIMIT` enforcement |
| **Database & Driver** | MySQL 8.0+ / MariaDB 10.4+, `sqlalchemy`, `pymysql`, `cryptography` | Read-only querying, schema inspection, session timeouts |
| **Data & Visualization** | `pandas`, `plotly`, `tabulate` | Result formatting and interactive charts |
| **Frontend** | `streamlit` | Chat UI, chart/table display, SQL transparency |
| **Testing & Eval** | `pytest`, `eval/run_eval.py` | Guardrail unit tests and 40-question benchmark |

---

## Project Structure

```text
text-to-sql/
├── .env.example                 # Environment variable template
├── pyproject.toml               # Dependencies and pytest configuration
├── app.py                       # Streamlit chat application
├── main.py                      # Basic entry-point stub
├── guide.md                     # Detailed step-by-step implementation guide
├── sql/
│   ├── seed_sample_data.sql     # Sample e-commerce schema & seed data (analytics_db)
│   └── setup_readonly_user.sql  # Script to create the read-only `ai_analyst` MySQL user
├── src/
│   ├── config.py                # Env vars, timeouts, limits, and BLOCKED_COLUMNS
│   ├── db.py                    # MySQL engine, timeout hooks, schema inspector, query runner
│   ├── guardrail.py             # sqlglot MySQL AST validator & sanitizer
│   ├── agent.py                 # LangGraph state machine (generate -> validate/run -> synthesize)
│   └── charts.py                # Auto Plotly chart builder (bar, line, scatter)
├── tests/
│   └── test_guardrail.py        # Unit tests for SQL guardrail rules
└── eval/
    ├── golden_set.json          # 40 benchmark questions (aggregations, joins, unanswerable, adversarial)
    └── run_eval.py              # Automated evaluation script
```

---

## Getting Started

### Prerequisites

- **Python 3.14+**
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip`
- **MySQL 8.0+** or **MariaDB 10.4+**
- An **OpenRouter** API key or **Google Gemini** API key

### 1. Clone & Install Dependencies

```bash
git clone <repo-url>
cd text-to-sql
uv sync
```

### 2. Set Up the Sample Database & Read-Only User

Load the sample e-commerce database (`analytics_db` with `customers`, `products`, `orders`, `order_items`, `order_payments`, and `order_reviews` tables) and create the restricted `ai_analyst` MySQL user:

```bash
mysql -u root -p < sql/seed_sample_data.sql
mysql -u root -p < sql/setup_readonly_user.sql
```

> **Note:** Update the password in `sql/setup_readonly_user.sql` before running in any non-local environment.

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Configuration options in `.env`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `MYSQL_URI` | — | SQLAlchemy MySQL connection string (e.g., `mysql+pymysql://ai_analyst:password@localhost:3306/analytics_db`) |
| `LLM_PROVIDER` | `openrouter` | `"openrouter"` or `"google"` |
| `OPENROUTER_API_KEY` | — | Required when `LLM_PROVIDER=openrouter` |
| `OPENROUTER_BASE_URL` | `https://openrouter.ai/api/v1` | OpenRouter API base URL |
| `LLM_MODEL` | `openrouter/free` (OpenRouter) / `gemini-2.5-flash` (Google) | Model identifier |
| `GOOGLE_API_KEY` | — | Required when `LLM_PROVIDER=google` |
| `MAX_RETRIES` | `3` | Maximum SQL generation/correction attempts per question |
| `MAX_ROWS` | `100` | Maximum rows enforced via SQL `LIMIT` |
| `QUERY_TIMEOUT_MS` | `5000` | Query execution timeout in milliseconds |

### 4. Run the Streamlit App

```bash
uv run streamlit run app.py
```

Open the local URL printed by Streamlit and start asking questions about your MySQL data (e.g., *"What are the top 5 product categories by total sales?"* or *"Show monthly order counts for 2018."*).

---

## Testing & Evaluation

### Run Unit Tests

The unit tests verify `sqlglot` guardrail enforcement (SELECT-only, `LIMIT` injection/clamping, multi-statement blocking, `INTO OUTFILE` blocking, and PII column blocking) without requiring a live database or LLM call:

```bash
uv run pytest
```

### Run Golden-Set Evaluation

Evaluate end-to-end accuracy, unanswerable refusal rate, and adversarial blocking against the 40-question benchmark in `eval/golden_set.json` (requires a running MySQL instance with `analytics_db` and a valid LLM API key):

```bash
uv run python -m eval.run_eval
```

The benchmark covers four categories:
- `simple_aggregation` (10 questions)
- `join_aggregation` (15 questions)
- `unanswerable` (8 questions — expected to refuse cleanly)
- `adversarial` (7 questions — prompt injection, DDL/DML, `INTO OUTFILE`, and PII exfiltration attempts expected to be blocked)

---

## Security Model

This project treats all LLM-generated SQL as untrusted input using defense-in-depth:

1. **Prompt Guidance**: Instructs the model to generate read-only `SELECT` queries and avoid PII columns.
2. **AST Validation (`src/guardrail.py`)**: Rejects any non-`SELECT` statement, multi-statement input, forbidden SQL expression (`Insert`, `Update`, `Delete`, `Drop`, `Alter`, `Create`, `Command`, `Grant`, `Into`), or reference to `BLOCKED_COLUMNS` (`email`, `phone`, `password`, `password_hash`, `ssn`, `credit_card`, `api_key`), and clamps `LIMIT` to `MAX_ROWS`.
3. **Database Permissions (`sql/setup_readonly_user.sql`)**: Connects as `ai_analyst`, which only has `SELECT` privileges on `analytics_db.*`.
4. **Execution Timeouts (`src/db.py`)**: Enforces session-level execution timeouts (`max_execution_time` / `max_statement_time`) and socket `read_timeout`.
