import pytest

from config.settings import PROJECT_ROOT, ConfigError, load_settings

SECRET = "s3cret!@#:/?"
VALID = {
    "DB_HOST": "localhost", "DB_PORT": "5432", "DB_NAME": "testdb",
    "DB_USER": "tester", "DB_PASSWORD": SECRET,
}


def test_load_valid_settings():
    s = load_settings(VALID)
    assert s.db_port == 5432
    assert s.log_level == "INFO"
    assert s.db_connect_timeout == 10


def test_missing_keys_raise():
    env = {k: v for k, v in VALID.items() if k not in ("DB_HOST", "DB_NAME")}
    with pytest.raises(ConfigError) as exc:
        load_settings(env)
    assert "DB_HOST" in str(exc.value) and "DB_NAME" in str(exc.value)


def test_placeholder_password_rejected():
    with pytest.raises(ConfigError):
        load_settings({**VALID, "DB_PASSWORD": "change_me"})


def test_invalid_port_rejected():
    with pytest.raises(ConfigError):
        load_settings({**VALID, "DB_PORT": "abc"})


def test_invalid_log_level_rejected():
    with pytest.raises(ConfigError):
        load_settings({**VALID, "LOG_LEVEL": "LOUD"})


def test_password_not_exposed_in_repr_or_url_string():
    s = load_settings(VALID)
    assert SECRET not in repr(s)
    assert SECRET not in str(s.database_url)


def test_special_character_password_survives_url_build():
    assert load_settings(VALID).database_url.password == SECRET


def test_relative_paths_resolve_to_project_root():
    s = load_settings({**VALID, "DATA_RAW_DIR": "data/raw"})
    assert s.data_raw_dir == PROJECT_ROOT / "data" / "raw"