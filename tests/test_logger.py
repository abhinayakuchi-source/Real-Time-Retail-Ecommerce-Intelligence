import logging

import pytest

from src.common.logger import ROOT_LOGGER_NAME, get_logger, reset_logging, setup_logging


@pytest.fixture(autouse=True)
def _clean_logging():
    reset_logging()
    yield
    reset_logging()


def test_setup_is_idempotent(tmp_path):
    setup_logging("INFO", tmp_path)
    setup_logging("INFO", tmp_path)
    assert len(logging.getLogger(ROOT_LOGGER_NAME).handlers) == 2  # console + file


def test_writes_to_file(tmp_path):
    root = setup_logging("INFO", tmp_path)
    logging.getLogger(f"{ROOT_LOGGER_NAME}.test").info("hello module one")
    for handler in root.handlers:
        handler.flush()
    assert "hello module one" in (tmp_path / "app.log").read_text(encoding="utf-8")


def test_get_logger_returns_child(tmp_path):
    setup_logging("DEBUG", tmp_path)
    assert get_logger("x").name == f"{ROOT_LOGGER_NAME}.x"