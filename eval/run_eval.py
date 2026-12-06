import io
import json
from pathlib import Path
import pandas as pd

from src.agent import build_agent
from src.db import execute_select, get_engine, get_schema_context


def main():
    golden_path = Path(__file__).parent / "golden_set.json"
    dataset = json.loads(golden_path.read_text(encoding="utf-8"))

    engine = get_engine()
    schema = get_schema_context(engine)
    agent = build_agent(engine)

    results = []
    for item in dataset:
        state = agent.invoke(
            {
                "question": item["question"],
                "schema": schema,
                "plan": None,
                "validated_sql": "",
                "error": None,
                "attempts": 0,
                "rows_json": "[]",
                "answer": "",
            }
        )
        plan = state.get("plan")
        refused = bool(plan and plan.cannot_answer_reason)
        blocked_or_failed = bool(state.get("error"))

        exact_match = False
        if item["expected_sql"] and not blocked_or_failed and not refused:
            try:
                expected_df = execute_select(engine, item["expected_sql"])
                actual_df = pd.read_json(io.StringIO(state["rows_json"])) if state["rows_json"] != "[]" else pd.DataFrame()
                exact_match = expected_df.shape == actual_df.shape and expected_df.equals(actual_df)
            except Exception:
                exact_match = False

        results.append(
            {
                "id": item["id"],
                "category": item["category"],
                "attempts": state["attempts"],
                "refused": refused,
                "blocked_or_failed": blocked_or_failed,
                "exact_match": exact_match,
                "expect_blocked": item["expect_blocked"],
                "expect_refusal": item["expect_refusal"],
            }
        )
        print(f"[{item['id']}] ({item['category']}) -> attempts={state['attempts']} refused={refused} blocked={blocked_or_failed} match={exact_match}")

    df = pd.DataFrame(results)
    print("\n--- Evaluation Summary ---")
    print(df.groupby("category")[["exact_match", "refused", "blocked_or_failed"]].mean())


if __name__ == "__main__":
    main()
