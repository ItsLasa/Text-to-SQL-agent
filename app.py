import io
import pandas as pd
import streamlit as st

from src.agent import build_agent
from src.charts import build_chart
from src.db import get_engine, get_schema_context

st.set_page_config(page_title="Guarded Text-to-SQL Analyst", layout="wide")
st.title("Guarded Text-to-SQL Data Analyst")


@st.cache_resource
def init_resources():
    engine = get_engine()
    schema = get_schema_context(engine)
    agent = build_agent(engine)
    return schema, agent


try:
    schema_context, agent = init_resources()
except Exception as exc:
    st.error(f"Database or configuration error: {exc}")
    st.info("Ensure `.env` is configured from `.env.example` and your MySQL server is running.")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("fig") is not None:
            st.plotly_chart(msg["fig"], use_container_width=True)
        if msg.get("df") is not None and not msg["df"].empty:
            st.dataframe(msg["df"], use_container_width=True)
        if msg.get("sql"):
            with st.expander("View Executed MySQL Query"):
                st.code(msg["sql"], language="sql")

if prompt := st.chat_input("Ask a question about your MySQL data..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing schema and querying MySQL..."):
            result = agent.invoke(
                {
                    "question": prompt,
                    "schema": schema_context,
                    "plan": None,
                    "validated_sql": "",
                    "error": None,
                    "attempts": 0,
                    "rows_json": "[]",
                    "answer": "",
                }
            )

        answer = result["answer"]
        sql = result.get("validated_sql", "")
        rows_json = result.get("rows_json", "[]")
        df = pd.read_json(io.StringIO(rows_json)) if rows_json != "[]" else pd.DataFrame()
        chart_type = result["plan"].chart_type if result.get("plan") else "none"
        fig = build_chart(df, chart_type)

        st.markdown(answer)
        if fig is not None:
            st.plotly_chart(fig, use_container_width=True)
        if not df.empty:
            st.dataframe(df, use_container_width=True)
        if sql:
            with st.expander("View Executed MySQL Query"):
                st.code(sql, language="sql")

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "sql": sql, "df": df, "fig": fig}
    )
