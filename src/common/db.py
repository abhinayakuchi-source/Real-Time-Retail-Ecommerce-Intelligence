"""PostgreSQL access: cached engine, safe connection scope, query helper."""
from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Dict, Iterator, Mapping, Optional

import pandas as pd
from pandas.errors import DatabaseError as PandasDatabaseError
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import SQLAlchemyError

from config.settings import Settings, get_settings
from src.common.logger import get_logger

logger = get_logger(__name__)

_engines: Dict[Settings, Engine] = {}


class DatabaseError(Exception):
    """Database failure with a sanitized message (no credentials)."""


def _describe(exc: SQLAlchemyError) -> str:
    orig = getattr(exc, "orig", None)
    message = str(orig if orig is not None else exc).strip().splitlines()
    first_line = message[0] if message else ""
    return f"{type(orig or exc).__name__}: {first_line}"


def get_engine(settings: Optional[Settings] = None) -> Engine:
    """Return a cached engine for these settings. No connection is made yet."""
    settings = settings or get_settings()
    engine = _engines.get(settings)
    if engine is None:
        engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=5,
            connect_args={"connect_timeout": settings.db_connect_timeout},
        )
        _engines[settings] = engine
        logger.debug("Created engine for %s@%s:%s/%s",
                     settings.db_user, settings.db_host, settings.db_port, settings.db_name)
    return engine


def dispose_engines() -> None:
    """Close all pooled connections."""
    for engine in _engines.values():
        engine.dispose()
    _engines.clear()


@contextmanager
def connection_scope(settings: Optional[Settings] = None) -> Iterator[Connection]:
    """Transactional connection: commits on success, rolls back on error."""
    engine = get_engine(settings)
    try:
        with engine.begin() as conn:
            yield conn
    except SQLAlchemyError as exc:
        message = _describe(exc)
        logger.error("Database error: %s", message)
        raise DatabaseError(message) from None


def read_sql(query: str, params: Optional[Mapping[str, Any]] = None,
             settings: Optional[Settings] = None) -> pd.DataFrame:
    """Run a parameterized SELECT and return a DataFrame. Use :name placeholders."""
    try:
        with connection_scope(settings) as conn:
            return pd.read_sql(text(query), conn, params=dict(params) if params else None)
    except PandasDatabaseError as exc:  # pandas wraps query errors in its own exception type
        cause = exc.__cause__
        message = (_describe(cause) if isinstance(cause, SQLAlchemyError)
                   else str(exc).splitlines()[0])
        logger.error("Database error: %s", message)
        raise DatabaseError(message) from None


def check_connection(settings: Optional[Settings] = None) -> Dict[str, str]:
    """Verify connectivity and return basic server info."""
    with connection_scope(settings) as conn:
        row = conn.execute(
            text("SELECT current_database(), current_user, version()")
        ).one()
    info = {"database": row[0], "user": row[1], "server": row[2]}
    logger.info("Connected to database '%s' as '%s'", info["database"], info["user"])
    return info