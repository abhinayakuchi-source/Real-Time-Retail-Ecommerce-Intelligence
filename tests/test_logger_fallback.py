import logging

from src.common.logger import ROOT_LOGGER_NAME, reset_logging, setup_logging


def test_unwritable_log_dir_falls_back_to_console(tmp_path):
    blocker = tmp_path / "not_a_folder"
    blocker.write_text("x")                      # a file, so a folder cannot be created under it
    try:
        root = setup_logging("INFO", blocker / "logs")
        assert len(root.handlers) == 1           # console only, no exception
        logging.getLogger(f"{ROOT_LOGGER_NAME}.t").info("still works")
    finally:
        reset_logging()