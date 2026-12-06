import io
from typing import Literal, TypedDict
import pandas as pd
from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI

from src.config import (
    LLM_MODEL,
    LLM_PROVIDER,
    MAX_RETRIES,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
)
from src.db import execute_select
from src.guardrail import SQLGuardrailError, validate_and_sanitize_sql


class SQLPlan(BaseModel):
    reasoning: str = Field(description="Step-by-step join, filter, and aggregation logic.")
    sql_query: str = Field(default="", description="Valid MySQL SELECT query.")
    chart_type: Literal["none", "bar", "line", "scatter"] = "none"
    cannot_answer_reason: str | None = Field(
        default=None,
        description="Populate if the schema lacks data to answer the question.",
    )


class AgentState(TypedDict):
    question: str
    schema: str
    plan: SQLPlan | None
    validated_sql: str
    error: str | None
    attempts: int
    rows_json: str
    answer: str


def _create_llm():
    """Instantiate the configured LLM client (OpenRouter or Google Gemini)."""
    if LLM_PROVIDER == "openrouter":
        if not OPENROUTER_API_KEY or OPENROUTER_API_KEY == "your_openrouter_api_key_here":
            raise ValueError("OPENROUTER_API_KEY is not configured in .env.")
        return ChatOpenAI(
            model=LLM_MODEL,
            api_key=OPENROUTER_API_KEY,
            base_url=OPENROUTER_BASE_URL,
            temperature=0,
        )
    if LLM_PROVIDER == "google":
        return ChatGoogleGenerativeAI(model=LLM_MODEL, temperature=0)
    raise ValueError(f"Unsupported LLM_PROVIDER: {LLM_PROVIDER!r}. Use 'openrouter' or 'google'.")


def build_agent(engine):
    """Build and compile the bounded self-correcting Text-to-SQL LangGraph agent."""
    llm = _create_llm()
    planner_llm = llm.with_structured_output(SQLPlan)

    def generate_sql(state: AgentState) -> dict:
        error_feedback = ""
        if state.get("error"):
            error_feedback = (
                f"\nYour previous SQL attempt failed.\n"
                f"Previous SQL: {state.get('validated_sql') or (state['plan'].sql_query if state.get('plan') else '')}\n"
                f"Error: {state['error']}\n"
                f"Fix the query using only valid tables and columns from the schema."
            )

        prompt = (
            "You are a senior MySQL data analyst. Generate a single read-only MySQL SELECT query.\n"
            "Use backticks for identifiers when needed. Never access PII columns.\n"
            "If the question cannot be answered from the schema, leave sql_query empty and set cannot_answer_reason.\n\n"
            f"Database Schema:\n{state['schema']}\n\n"
            f"User Question: {state['question']}\n"
            f"{error_feedback}"
        )
        plan: SQLPlan = planner_llm.invoke(prompt)
        return {"plan": plan, "attempts": state["attempts"] + 1, "error": None}

    def validate_and_run(state: AgentState) -> dict:
        plan = state["plan"]
        if not plan or plan.cannot_answer_reason:
            return {"error": None, "rows_json": "[]"}

        try:
            safe_sql = validate_and_sanitize_sql(plan.sql_query)
            df = execute_select(engine, safe_sql)
            return {
                "validated_sql": safe_sql,
                "rows_json": df.to_json(orient="records"),
                "error": None,
            }
        except (SQLGuardrailError, Exception) as exc:
            return {"validated_sql": plan.sql_query, "error": str(exc)}

    def route_after_run(state: AgentState) -> str:
        if state.get("error") and state["attempts"] < MAX_RETRIES:
            return "generate_sql"
        return "synthesize"

    def synthesize(state: AgentState) -> dict:
        plan = state["plan"]
        if plan and plan.cannot_answer_reason:
            return {"answer": f"I cannot answer this from the current database: {plan.cannot_answer_reason}"}

        if state.get("error"):
            return {
                "answer": (
                    f"I could not execute a valid query after {state['attempts']} attempts. "
                    f"Last error: `{state['error']}`"
                )
            }

        df = pd.read_json(io.StringIO(state["rows_json"])) if state["rows_json"] != "[]" else pd.DataFrame()
        preview = df.head(50).to_markdown(index=False) if not df.empty else "(0 rows returned)"

        summary_prompt = (
            f"User Question: {state['question']}\n"
            f"Executed MySQL Query:\n```sql\n{state['validated_sql']}\n```\n"
            f"Query Results (up to 50 rows):\n{preview}\n\n"
            "Write a clear, concise business answer grounded strictly in the returned rows."
        )
        response = llm.invoke(summary_prompt)
        return {"answer": response.content}

    graph = StateGraph(AgentState)
    graph.add_node("generate_sql", generate_sql)
    graph.add_node("validate_and_run", validate_and_run)
    graph.add_node("synthesize", synthesize)

    graph.set_entry_point("generate_sql")
    graph.add_edge("generate_sql", "validate_and_run")
    graph.add_conditional_edges(
        "validate_and_run",
        route_after_run,
        {"generate_sql": "generate_sql", "synthesize": "synthesize"},
    )
    graph.add_edge("synthesize", END)
    return graph.compile()
