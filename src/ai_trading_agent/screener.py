"""Factor screener, stock scanner and stock picker for US equities.

This module is the new screening layer. It ranks a US universe cross-sectionally
on factors that survive out-of-sample in the academic record (momentum, low
volatility, liquidity, trend) and returns a ranked list you can pipe into the
rest of the agent.

Three entry points, one engine:

* :func:`screen` - rank a universe and return the rows
* :func:`scan`   - alias kept for the ``scan`` command, returns the same rows
* :func:`pick`   - return only the top N symbols

The data path is yfinance batch download, so 500 tickers cost a handful of
requests. Every factor is computed from adjusted closes and dollar volume only,
which keeps the screener usable when fundamentals are missing.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

PRESETS: dict[str, dict[str, float]] = {
    # momentum leads, the rest is guard rail
    "momentum": {"momentum": 0.45, "trend": 0.25, "liquidity": 0.15, "stability": 0.10, "reversal": 0.05},
    # cheap-and-steady: stability and liquidity carry it
    "quality": {"stability": 0.40, "liquidity": 0.25, "trend": 0.20, "momentum": 0.15},
    # what fell hard but is still liquid
    "reversal": {"reversal": 0.45, "liquidity": 0.25, "stability": 0.20, "trend": 0.10},
    # traded value only, capacity over signal
    "liquidity": {"liquidity": 0.55, "stability": 0.20, "trend": 0.15, "momentum": 0.10},
    # everything, equalish
    "balanced": {"momentum": 0.25, "trend": 0.20, "stability": 0.20, "liquidity": 0.20, "reversal": 0.15},
}

DEFAULT_PRESET = "momentum"


@dataclass
class ScreenRow:
    symbol: str
    score: float
    close: float
    change_1d: float
    momentum_3m: float
    momentum_6m: float
    trend: float
    volatility: float
    dollar_volume: float
    drawdown: float
    factors: dict[str, float] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "score": round(self.score, 2),
            "close": round(self.close, 2),
            "change_1d": round(self.change_1d, 4),
            "momentum_3m": round(self.momentum_3m, 4),
            "momentum_6m": round(self.momentum_6m, 4),
            "trend": round(self.trend, 4),
            "volatility": round(self.volatility, 4),
            "dollar_volume": round(self.dollar_volume, 0),
            "drawdown": round(self.drawdown, 4),
            "factors": {k: round(v, 4) for k, v in self.factors.items()},
        }


def _pct(series: pd.Series, window: int) -> float:
    if len(series) <= window:
        return float("nan")
    old = float(series.iloc[-window - 1])
    if old <= 0:
        return float("nan")
    return float(series.iloc[-1]) / old - 1.0


def _safe(x: float) -> float:
    return 0.0 if x is None or (isinstance(x, float) and math.isnan(x)) else float(x)


def _zscore(values: dict[str, float]) -> dict[str, float]:
    """Cross-sectional z-score, clipped at +-3 so one outlier cannot own the rank."""
    clean = {k: v for k, v in values.items() if not math.isnan(v)}
    if len(clean) < 3:
        return {k: 0.0 for k in values}
    s = pd.Series(clean)
    mu, sd = float(s.mean()), float(s.std(ddof=0))
    if sd == 0:
        return {k: 0.0 for k in values}
    out: dict[str, float] = {}
    for k, v in values.items():
        z = 0.0 if math.isnan(v) else (v - mu) / sd
        out[k] = max(-3.0, min(3.0, z))
    return out


def fetch_prices(symbols: Sequence[str], lookback_days: int = 400) -> pd.DataFrame:
    """Batch download adjusted closes and volume for every symbol."""
    import yfinance as yf

    end = date.today() + timedelta(days=1)
    start = end - timedelta(days=lookback_days)
    raw = yf.download(
        tickers=list(symbols),
        start=start.isoformat(),
        end=end.isoformat(),
        auto_adjust=True,
        progress=False,
        group_by="column",
        threads=True,
    )
    if raw is None or raw.empty:
        return pd.DataFrame()
    return raw


def _frames_from_raw(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split a yfinance batch frame into closes and volumes, single or multi ticker."""
    if isinstance(raw.columns, pd.MultiIndex):
        close = raw["Close"]
        vol = raw["Volume"]
    else:
        close = raw[["Close"]]
        vol = raw[["Volume"]]
    return close, vol


def screen(
    symbols: Sequence[str],
    preset: str = DEFAULT_PRESET,
    weights: dict[str, float] | None = None,
    min_dollar_volume: float = 5_000_000,
    min_price: float = 3.0,
    max_volatility: float = 1.20,
    top: int | None = None,
    raw: pd.DataFrame | None = None,
) -> list[ScreenRow]:
    """Rank ``symbols`` on the chosen factor preset and return the ordered rows."""
    weights = weights or PRESETS.get(preset, PRESETS[DEFAULT_PRESET])
    unknown = set(weights) - {"momentum", "trend", "stability", "liquidity", "reversal"}
    if unknown:
        raise ValueError(f"unknown factor(s): {', '.join(sorted(unknown))}")

    frame = raw if raw is not None else fetch_prices(symbols)
    if frame is None or frame.empty:
        return []
    close, volume = _frames_from_raw(frame)

    raw_metrics: dict[str, dict[str, float]] = {}
    for sym in close.columns:
        s = close[sym].dropna()
        v = volume[sym].reindex(s.index).fillna(0.0)
        if len(s) < 70:
            continue
        price = float(s.iloc[-1])
        if price < min_price:
            continue
        dollar_vol = float((s * v).tail(30).mean())
        if dollar_vol < min_dollar_volume:
            continue
        ret = s.pct_change().dropna()
        vol_ann = float(ret.tail(60).std(ddof=0)) * math.sqrt(252)
        if not (0 < vol_ann <= max_volatility):
            continue
        high = float(s.tail(252).max())
        raw_metrics[sym] = {
            "close": price,
            "change_1d": _safe(_pct(s, 1)),
            "momentum_3m": _safe(_pct(s, 63)),
            "momentum_6m": _safe(_pct(s, 126)),
            "trend": _safe(price / float(s.tail(50).mean()) - 1.0),
            "volatility": vol_ann,
            "dollar_volume": dollar_vol,
            "drawdown": _safe(price / high - 1.0),
        }

    if not raw_metrics:
        return []

    # factor z-scores
    f_momentum = _zscore({k: 0.6 * m["momentum_3m"] + 0.4 * m["momentum_6m"] for k, m in raw_metrics.items()})
    f_trend = _zscore({k: m["trend"] for k, m in raw_metrics.items()})
    f_stability = _zscore({k: -m["volatility"] for k, m in raw_metrics.items()})
    f_liquidity = _zscore({k: math.log1p(m["dollar_volume"]) for k, m in raw_metrics.items()})
    # reversal wants names that fell hard: drawdown is negative, so favour the deep end
    f_reversal = _zscore({k: -m["drawdown"] for k, m in raw_metrics.items()})

    rows: list[ScreenRow] = []
    for sym, m in raw_metrics.items():
        factors = {
            "momentum": f_momentum[sym],
            "trend": f_trend[sym],
            "stability": f_stability[sym],
            "liquidity": f_liquidity[sym],
            "reversal": f_reversal[sym],
        }
        score = sum(weights.get(k, 0.0) * v for k, v in factors.items())
        rows.append(
            ScreenRow(
                symbol=sym,
                score=score,
                close=m["close"],
                change_1d=m["change_1d"],
                momentum_3m=m["momentum_3m"],
                momentum_6m=m["momentum_6m"],
                trend=m["trend"],
                volatility=m["volatility"],
                dollar_volume=m["dollar_volume"],
                drawdown=m["drawdown"],
                factors=factors,
            )
        )
    rows.sort(key=lambda r: r.score, reverse=True)
    return rows[:top] if top else rows


def scan(symbols: Sequence[str], **kwargs) -> list[ScreenRow]:
    """Alias for :func:`screen`; the ``scan`` command runs the same engine."""
    return screen(symbols, **kwargs)


def pick(symbols: Sequence[str], n: int = 10, **kwargs) -> list[str]:
    """Return only the top ``n`` symbols, the way a picker is used."""
    return [r.symbol for r in screen(symbols, top=n, **kwargs)]


def universe_from_preset(name: str) -> list[str]:
    """Resolve a universe preset name to symbols, falling back to the S&P 500 list."""
    from .universe import preset_symbols

    return list(preset_symbols(name))


def to_dataframe(rows: Iterable[ScreenRow]) -> pd.DataFrame:
    """Turn rows into a tidy frame for JSON output or plotting."""
    return pd.DataFrame([r.as_dict() for r in rows])


__all__ = [
    "PRESETS",
    "DEFAULT_PRESET",
    "ScreenRow",
    "screen",
    "scan",
    "pick",
    "fetch_prices",
    "universe_from_preset",
    "to_dataframe",
]
