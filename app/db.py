from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


class Database:
    """Hands out connections. Services open transactions explicitly."""

    def __init__(self, url: str) -> None:
        self._url = url

    @contextmanager
    def connection(self) -> Iterator[psycopg.Connection]:
        # autocommit=True: nothing is implicit, so `with conn.transaction()`
        # maps exactly to BEGIN ... COMMIT / ROLLBACK.
        with psycopg.connect(self._url, autocommit=True, row_factory=dict_row) as conn:
            yield conn
