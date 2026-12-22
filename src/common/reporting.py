"""Pure helpers for generated Markdown reports (no database access)."""
from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Iterable, Optional, Sequence

import numpy as np
import pandas as pd


def format_cell(value: Any) -> str:
    """Format one value for a Markdown table cell. Missing values become an empty cell."""
    if value is None or value is pd.NaT:
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "yes" if value else "no"
    if isinstance(value, (int, np.integer)):
        return f"{int(value):,}"
    if isinstance(value, (float, np.floating)):
        return "" if math.isnan(value) else f"{float(value):,.2f}"
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return str(value)[:19]
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def markdown_table(df: pd.DataFrame, columns: Optional[Sequence[str]] = None) -> str:
    """Render a DataFrame as a Markdown table. An empty frame renders as '_no rows_'."""
    if df is None or df.empty:
        return "_no rows_"
    cols = list(columns) if columns else list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |",
             "|" + "|".join("---" for _ in cols) + "|"]
    for row in df[cols].astype(object).itertuples(index=False):
        lines.append("| " + " | ".join(format_cell(v) for v in row) + " |")
    return "\n".join(lines)


def section(title: str, body: Iterable[str], level: int = 2) -> str:
    return f"{'#' * level} {title}\n\n" + "\n".join(body).rstrip() + "\n"