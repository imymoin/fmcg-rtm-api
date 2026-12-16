from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from datetime import datetime, timezone
from urllib.parse import unquote, urlsplit

import pymysql
from pymysql.cursors import DictCursor


def connect_args(url: str) -> dict:
    """mysql://user:password@host:port/dbname -> PyMySQL keyword arguments."""
    parts = urlsplit(url)
    return {
        "host": parts.hostname or "127.0.0.1",
        "port": parts.port or 3306,
        "user": unquote(parts.username or ""),
        "password": unquote(parts.password or ""),
        "database": parts.path.lstrip("/"),
        "charset": "utf8mb4",
    }


def to_utc(moment: datetime) -> datetime:
    """MySQL DATETIME has no timezone, so everything is stored as naive UTC."""
    return moment.astimezone(timezone.utc).replace(tzinfo=None)


def placeholders(values: Sequence) -> str:
    """'%s,%s,%s' for an IN (...) list. Values are still passed as parameters."""
    return ",".join(["%s"] * len(values))


class Connection:
    def __init__(self, raw: pymysql.connections.Connection) -> None:
        self._raw = raw

    def execute(self, sql: str, params: Sequence | None = None) -> DictCursor:
        cursor = self._raw.cursor()
        cursor.execute(sql, params)
        return cursor

    def executemany(self, sql: str, rows: list[tuple]) -> None:
        with self._raw.cursor() as cursor:
            cursor.executemany(sql, rows)

    @contextmanager
    def transaction(self) -> Iterator[None]:
        self._raw.begin()
        try:
            yield
        except BaseException:
            self._raw.rollback()
            raise
        else:
            self._raw.commit()


class Database:
    """Hands out connections. Services open transactions explicitly."""

    def __init__(self, url: str) -> None:
        self._args = connect_args(url)

    @contextmanager
    def connection(self) -> Iterator[Connection]:
        # READ COMMITTED: a transaction that waited on a row lock sees the
        # other transaction's committed data in its later reads.
        raw = pymysql.connect(
            **self._args, autocommit=True, cursorclass=DictCursor,
            init_command="SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED")
        try:
            yield Connection(raw)
        finally:
            raw.close()
