"""Gestion proactive des risques financiers & optimisation de portefeuille (Markowitz + VaR)."""

from datetime import UTC, datetime
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from src.etl.storage import HybridStorage

TRADING_DAYS = 252


def compute_portfolio_risk_and_weights(
    force_local: bool = False,
    risk_free_rate: float = 0.02,
) -> dict[str, Any]:
    """Calcule rendement, volatilité, VaR 95%, ratio de Sharpe et allocation optimale Markowitz."""
    storage = HybridStorage(force_local=force_local)
    try:
        df_market = storage.read_table("market_prices")
        if df_market.empty:
            raise ValueError("Table `market_prices` vide : exécuter l'ETL d'abord.")

        pivot = (
            df_market.pivot_table(index="trade_date", columns="symbol", values="close_price")
            .sort_index()
            .dropna(how="any")
        )
        returns = pivot.pct_change().dropna()
        symbols = list(returns.columns)
        n_assets = len(symbols)

        mean_daily = returns.mean()
        cov_daily = returns.cov()

        # Optimisation : maximisation du ratio de Sharpe sous contrainte somme(poids) = 1, 0 <= w <= 1
        def neg_sharpe(weights: np.ndarray) -> float:
            port_ret = float(np.dot(weights, mean_daily) * TRADING_DAYS)
            port_vol = float(np.sqrt(np.dot(weights.T, np.dot(cov_daily * TRADING_DAYS, weights))))
            return -(port_ret - risk_free_rate) / max(port_vol, 1e-8)

        init_weights = np.array([1.0 / n_assets] * n_assets)
        bounds = tuple((0.0, 1.0) for _ in range(n_assets))
        constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1.0},)

        opt = minimize(neg_sharpe, init_weights, method="SLSQP", bounds=bounds, constraints=constraints)
        opt_weights = opt.x if opt.success else init_weights

        now_ts = datetime.now(UTC)
        asset_rows: list[dict[str, Any]] = []
        for idx, sym in enumerate(symbols):
            r = returns[sym]
            ann_ret = float(r.mean() * TRADING_DAYS)
            ann_vol = float(r.std() * np.sqrt(TRADING_DAYS))
            var_95 = float(np.percentile(r, 5))
            sharpe = (ann_ret - risk_free_rate) / max(ann_vol, 1e-8)
            asset_rows.append(
                {
                    "computed_at": now_ts.isoformat(),
                    "asset_symbol": sym,
                    "annualized_return": round(ann_ret, 6),
                    "annualized_volatility": round(ann_vol, 6),
                    "var_95": round(var_95, 6),
                    "sharpe_ratio": round(sharpe, 6),
                    "recommended_weight": round(float(opt_weights[idx]), 6),
                }
            )

        df_metrics = pd.DataFrame(asset_rows)
        storage.save_dataframe(df_metrics, "portfolio_risk_metrics", if_exists="replace")

        port_returns = returns.values @ opt_weights
        port_ann_ret = float(np.mean(port_returns) * TRADING_DAYS)
        port_ann_vol = float(np.std(port_returns) * np.sqrt(TRADING_DAYS))
        port_var_95 = float(np.percentile(port_returns, 5))
        port_sharpe = (port_ann_ret - risk_free_rate) / max(port_ann_vol, 1e-8)

        summary = {
            "computed_at": now_ts.isoformat(),
            "portfolio_annualized_return": round(port_ann_ret, 4),
            "portfolio_annualized_volatility": round(port_ann_vol, 4),
            "portfolio_var_95_daily": round(port_var_95, 4),
            "portfolio_sharpe_ratio": round(port_sharpe, 4),
            "assets": asset_rows,
        }
        storage.insert_nosql_documents("risk_snapshots", [summary])
        return summary
    finally:
        storage.close()
