"""Integration tests run against a real MySQL, in a separate database."""
import os
from dataclasses import replace

import pymysql
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import connect_args
from app.main import create_app
from seed import seed

TEST_URL = os.getenv("TEST_DATABASE_URL", "mysql://rtm:rtm@127.0.0.1:3306/rtm_test")


def _ensure_database(url: str) -> None:
    args = connect_args(url)
    name = args.pop("database")
    # The tests drop tables, so refuse to run against a non-test database.
    if not name.endswith("_test") or not name.replace("_", "").isalnum():
        pytest.exit(f"TEST_DATABASE_URL must name a *_test database, got '{name}'")
    with pymysql.connect(**args) as conn, conn.cursor() as cursor:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}`")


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
        with pymysql.connect(**connect_args(database_url), autocommit=True) as conn:
            with conn.cursor() as cursor:
                cursor.execute(statement, params or None)
                return cursor.fetchall()
    return run


@pytest.fixture
def checked_in(client):
    response = client.post("/api/v1/visits/check-in", json={
        "sales_rep_id": "rep_1", "outlet_id": "out_1", "lat": 28.7980, "lng": 76.1325})
    assert response.status_code == 201
