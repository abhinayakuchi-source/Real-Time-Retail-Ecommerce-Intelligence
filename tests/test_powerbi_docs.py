import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs" / "powerbi"
DAX = (DOCS / "dax_measures.md").read_text(encoding="utf-8")
SECTIONS = re.split(r"(?m)^### (?=\d+\. )", DAX)[1:]


def _parse():
    parsed = []
    for section in SECTIONS:
        title = section.splitlines()[0]
        number, name = re.match(r"(\d+)\. (.+)", title).groups()
        block = re.search(r"```dax\n(.*?)```", section, re.S)
        parsed.append((int(number), name.strip(), section, block.group(1) if block else None))
    return parsed


def test_at_least_thirty_measures():
    assert len(_parse()) >= 30


def test_numbering_is_sequential_and_names_unique():
    parsed = _parse()
    assert [p[0] for p in parsed] == list(range(1, len(parsed) + 1))
    names = [p[1] for p in parsed]
    assert len(names) == len(set(names))


def test_every_measure_is_documented():
    for number, name, section, block in _parse():
        assert block is not None, name
        assert "**Home table:**" in section and "**Purpose:**" in section, name
        assert "**Notes:**" in section, name


def test_dax_definition_matches_heading():
    for _, name, _, block in _parse():
        assert block.strip().startswith(f"{name} ="), name


def test_measure_references_resolve():
    names = {p[1] for p in _parse()}
    for _, name, _, block in _parse():
        aliases = set(re.findall(r'"([^"]+)"', block))
        for ref in re.findall(r"(?<![\w\]'])\[([^\]]+)\]", block):
            assert ref in names or ref in aliases, f"{name} references unknown [{ref}]"


def test_parentheses_balance():
    for _, name, _, block in _parse():
        assert block.count("(") == block.count(")"), name


def test_blank_safe_patterns():
    assert "<> BLANK()" not in DAX and "= BLANK()" not in DAX


def test_six_report_pages_documented():
    pages = (DOCS / "model_and_pages.md").read_text(encoding="utf-8")
    assert len(re.findall(r"(?m)^## Page \d: ", pages)) == 6