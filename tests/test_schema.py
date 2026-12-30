"""The schema should reject bad data on its own, before any Python checks."""

import os
from datetime import date

import psycopg
import pytest

from gse_pulse.migrate import migrate

URL = os.environ.get("DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="DATABASE_URL not set")


@pytest.fixture
def conn():
    with psycopg.connect(URL) as c:
        c.execute("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
        c.commit()
        migrate(URL)
        c.execute(
            "INSERT INTO stocks (ticker, name, sector) VALUES ('MTNGH', 'MTN Ghana', 'Telecoms')"
        )
        yield c
        c.rollback()


def insert_price(c, **over):
    row = {"ticker": "MTNGH", "trade_date": date(2027, 1, 4), "close": "2.50",
           "high": None, "low": None, "volume": 1000, "source": "test"} | over
    c.execute(
        "INSERT INTO daily_prices (ticker, trade_date, close, high, low, volume, source)"
        " VALUES (%(ticker)s, %(trade_date)s, %(close)s, %(high)s, %(low)s,"
        " %(volume)s, %(source)s)",
        row,
    )


def test_migrate_is_idempotent(conn):
    assert migrate(URL) == []


def test_valid_price_inserts(conn):
    insert_price(conn)
    assert conn.execute("SELECT count(*) FROM daily_prices").fetchone()[0] == 1


def test_one_price_per_stock_per_day(conn):
    insert_price(conn)
    with pytest.raises(psycopg.errors.UniqueViolation):
        insert_price(conn)


@pytest.mark.parametrize("bad", [
    {"close": "0"},
    {"close": "-1"},
    {"volume": -5},
    {"high": "2.00", "low": "3.00"},
    {"ticker": "NOPE"},
])
def test_bad_prices_are_rejected(conn, bad):
    with pytest.raises((psycopg.errors.CheckViolation, psycopg.errors.ForeignKeyViolation)):
        insert_price(conn, **bad)


def test_lowercase_ticker_rejected(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO stocks (ticker, name) VALUES ('gcb', 'GCB Bank')")


def test_finished_run_needs_finished_at(conn):
    with pytest.raises(psycopg.errors.CheckViolation):
        conn.execute("INSERT INTO ingestion_runs (status, source) VALUES ('succeeded', 'test')")
