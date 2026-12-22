import numpy as np
import pandas as pd

from src.common.reporting import format_cell, markdown_table, section


def test_format_cell_types():
    assert format_cell(None) == "" and format_cell(float("nan")) == "" and format_cell(pd.NaT) == ""
    assert format_cell(True) == "yes" and format_cell(np.bool_(False)) == "no"
    assert format_cell(1234567) == "1,234,567" and format_cell(np.int64(5)) == "5"
    assert format_cell(1234.5) == "1,234.50" and format_cell(np.float64(2.0)) == "2.00"
    assert format_cell("a|b\nc") == "a\\|b c"
    assert format_cell(pd.Timestamp("2020-01-02 03:04:05.678")) == "2020-01-02 03:04:05"


def test_markdown_table_shape():
    df = pd.DataFrame({"a": [1, 2], "b": ["x", None]})
    lines = markdown_table(df).splitlines()
    assert lines[0] == "| a | b |" and lines[1] == "|---|---|"
    assert lines[2] == "| 1 | x |" and lines[3] == "| 2 |  |"


def test_markdown_table_empty_and_column_subset():
    assert markdown_table(pd.DataFrame({"a": []})) == "_no rows_"
    df = pd.DataFrame({"a": [1], "b": [2]})
    assert markdown_table(df, ["b"]).splitlines()[0] == "| b |"


def test_section_levels():
    assert section("T", ["x"], level=3).startswith("### T\n\nx")