from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_KEYS = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD", "LOG_LEVEL"]


def test_env_example_has_required_keys():
    text = (ROOT / ".env.example").read_text()
    for key in REQUIRED_KEYS:
        assert f"{key}=" in text


def test_env_is_gitignored():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert ".env" in lines


def test_env_example_has_no_real_password():
    text = (ROOT / ".env.example").read_text()
    assert "DB_PASSWORD=change_me" in text


def test_expected_folders_exist():
    for folder in ["config", "src/common", "src/etl", "sql/ddl", "streamlit_app/pages", "tests"]:
        assert (ROOT / folder).is_dir(), folder