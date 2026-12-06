import pandas as pd
import plotly.express as px


def build_chart(df: pd.DataFrame, chart_type: str):
    """Build a Plotly figure when the DataFrame has at least 2 rows and 2 columns."""
    if df.empty or len(df) < 2 or df.shape[1] < 2 or chart_type == "none":
        return None

    x_col, y_col = df.columns[0], df.columns[1]
    if not pd.api.types.is_numeric_dtype(df[y_col]):
        return None

    if chart_type == "bar":
        return px.bar(df, x=x_col, y=y_col, template="plotly_dark")
    if chart_type == "line":
        return px.line(df, x=x_col, y=y_col, markers=True, template="plotly_dark")
    if chart_type == "scatter":
        return px.scatter(df, x=x_col, y=y_col, template="plotly_dark")
    return None
