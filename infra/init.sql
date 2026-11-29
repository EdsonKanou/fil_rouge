-- Schéma relationnel FinRisk Analytics (PostgreSQL)
-- Phase 2 (RNCP38919BC02)

CREATE TABLE IF NOT EXISTS market_prices (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(32) NOT NULL,
    trade_date DATE NOT NULL,
    open_price NUMERIC(14, 4) NOT NULL,
    high_price NUMERIC(14, 4) NOT NULL,
    low_price NUMERIC(14, 4) NOT NULL,
    close_price NUMERIC(14, 4) NOT NULL,
    volume BIGINT NOT NULL DEFAULT 0,
    source VARCHAR(32) NOT NULL,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_market_symbol_date UNIQUE (symbol, trade_date)
);

CREATE TABLE IF NOT EXISTS fx_rates (
    id SERIAL PRIMARY KEY,
    base_currency VARCHAR(8) NOT NULL,
    quote_currency VARCHAR(8) NOT NULL,
    rate_date DATE NOT NULL,
    rate_value NUMERIC(14, 6) NOT NULL,
    source VARCHAR(32) NOT NULL,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_fx_pair_date UNIQUE (base_currency, quote_currency, rate_date)
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id VARCHAR(64) PRIMARY KEY,
    customer_pseudo_id VARCHAR(64) NOT NULL, -- Pseudonymisé SHA-256 (RGPD)
    tx_timestamp TIMESTAMP NOT NULL,
    tx_type VARCHAR(32) NOT NULL,
    amount NUMERIC(14, 2) NOT NULL,
    currency VARCHAR(8) NOT NULL DEFAULT 'EUR',
    merchant_category VARCHAR(64) NOT NULL,
    is_international BOOLEAN NOT NULL DEFAULT FALSE,
    velocity_1h INTEGER NOT NULL DEFAULT 1,
    is_fraud_label INTEGER,
    fraud_score NUMERIC(6, 4),
    is_fraud_predicted INTEGER,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_ts ON transactions (tx_timestamp);
CREATE INDEX IF NOT EXISTS idx_transactions_pseudo ON transactions (customer_pseudo_id);

CREATE TABLE IF NOT EXISTS portfolio_risk_metrics (
    id SERIAL PRIMARY KEY,
    computed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    asset_symbol VARCHAR(32) NOT NULL,
    annualized_return NUMERIC(10, 6) NOT NULL,
    annualized_volatility NUMERIC(10, 6) NOT NULL,
    var_95 NUMERIC(10, 6) NOT NULL,
    sharpe_ratio NUMERIC(10, 6) NOT NULL,
    recommended_weight NUMERIC(8, 6) NOT NULL
);
