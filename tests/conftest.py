"""Integration tests run against a real PostgreSQL, in a separate database."""
import os
from dataclasses import replace

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from app.config import Settings
from app.main import create_app
from seed import seed

TEST_URL = os.getenv("TEST_DATABASE_URL", "postgresql://rtm:rtm@localhost:5432/rtm_test")


def _ensure_database(url: str) -> None:
    name = conninfo_to_dict(url)["dbname"]
    # The tests drop tables, so refuse to run against a non-test database.
    if not name.endswith("_test"):
        pytest.exit(f"TEST_DATABASE_URL must name a *_test database, got '{name}'")
    with psycopg.connect(make_conninfo(url, dbname="postgres"), autocommit=True) as conn:
        if not conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone():
            conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture(scope="session")
def database_url() -> str:
    _ensure_database(TEST_URL)
    return TEST_URL


@pytest.fixture
def client(database_url):
    seed(database_url)  # fresh data for every test
    settings = replace(Settings.from_env(), database_url=database_url, llm_api_key=None)
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def query(database_url):
    def run(statement: str, *params):
        with psycopg.connect(database_url) as conn:
            return conn.execute(statement, params).fetchall()
    return run


@pytest.fixture
def checked_in(client):
    response = client.post("/api/v1/visits/check-in", json={
        "sales_rep_id": "rep_1", "outlet_id": "out_1", "lat": 28.7980, "lng": 76.1325})
    assert response.status_code == 201
