-- 001_init.sql — core tables for GSE Pulse.
-- Prices are in Ghana cedis (GHS). NUMERIC, never FLOAT, for money.

CREATE TABLE stocks (
    ticker      TEXT PRIMARY KEY CHECK (ticker = upper(ticker) AND length(ticker) BETWEEN 2 AND 12),
    name        TEXT NOT NULL,
    sector      TEXT,
    is_active   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One row per stock per trading day. GSE sources often publish only the
-- closing price and volume, so open/high/low are optional.
CREATE TABLE daily_prices (
    ticker      TEXT NOT NULL REFERENCES stocks(ticker) ON UPDATE CASCADE,
    trade_date  DATE NOT NULL,
    open        NUMERIC(12, 4) CHECK (open  > 0),
    high        NUMERIC(12, 4) CHECK (high  > 0),
    low         NUMERIC(12, 4) CHECK (low   > 0),
    close       NUMERIC(12, 4) NOT NULL CHECK (close > 0),
    volume      BIGINT NOT NULL DEFAULT 0 CHECK (volume >= 0),
    source      TEXT NOT NULL,
    fetched_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (ticker, trade_date),
    CHECK (high IS NULL OR low IS NULL OR high >= low)
);

-- Price history queries go "latest first" for one ticker; the primary key
-- covers (ticker, trade_date). This index serves "all stocks on a date".
CREATE INDEX daily_prices_trade_date_idx ON daily_prices (trade_date);

-- Every ingestion run is logged, so "did it run today?" is one query.
CREATE TABLE ingestion_runs (
    id             BIGSERIAL PRIMARY KEY,
    started_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at    TIMESTAMPTZ,
    status         TEXT NOT NULL DEFAULT 'running'
                   CHECK (status IN ('running', 'succeeded', 'failed')),
    source         TEXT NOT NULL,
    rows_upserted  INTEGER NOT NULL DEFAULT 0 CHECK (rows_upserted >= 0),
    error          TEXT,
    CHECK ((status = 'running') = (finished_at IS NULL))
);
