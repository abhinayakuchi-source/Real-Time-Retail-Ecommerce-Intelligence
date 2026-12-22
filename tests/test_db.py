import pytest

from config.settings import ConfigError, load_settings
from src.common.db import DatabaseError, check_connection, dispose_engines, get_engine, read_sql

UNREACHABLE = load_settings({
    "DB_HOST": "127.0.0.1", "DB_PORT": "1", "DB_NAME": "x",
    "DB_USER": "x", "DB_PASSWORD": "not-a-real-password", "DB_CONNECT_TIMEOUT": "2",
})


@pytest.fixture(autouse=True)
def _dispose():
    yield
    dispose_engines()


def test_unreachable_db_raises_sanitized_error():
    with pytest.raises(DatabaseError) as exc:
        check_connection(UNREACHABLE)
    assert "not-a-real-password" not in str(exc.value)


def test_engine_is_cached():
    assert get_engine(UNREACHABLE) is get_engine(UNREACHABLE)


@pytest.mark.integration
def test_live_connection():
    try:
        info = check_connection()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    assert info["database"]


@pytest.mark.integration
def test_query_error_becomes_project_database_error():
    try:
        check_connection()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    with pytest.raises(DatabaseError):
        read_sql("SELECT * FROM analytics.table_that_does_not_exist_xyz")