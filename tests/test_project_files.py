import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import check_project_files as cpf  # noqa: E402


def test_checker_finds_everything_missing_in_empty_tree(tmp_path):
    assert set(cpf.find_missing(tmp_path)) == set(cpf.MANIFEST)


def test_checker_detects_empty_and_broken_files(tmp_path):
    for rel in cpf.MANIFEST:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x = 1\n" if rel.endswith(".py") else "text\n")
    assert cpf.find_missing(tmp_path) == []
    (tmp_path / "scripts/run_core.py").write_text("")
    (tmp_path / "src/etl/load.py").write_text("def broken(:\n")
    assert cpf.find_empty(tmp_path) == ["scripts/run_core.py"]
    assert [b[0] for b in cpf.find_syntax_errors(tmp_path)] == ["src/etl/load.py"]


def test_real_project_is_complete():
    assert cpf.find_missing(ROOT) == [], "run: python scripts/check_project_files.py"


def test_real_project_has_no_empty_or_broken_files():
    assert cpf.find_empty(ROOT) == []
    assert cpf.find_syntax_errors(ROOT) == []