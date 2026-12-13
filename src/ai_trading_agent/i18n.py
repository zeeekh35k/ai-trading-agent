"""English / Chinese labels for the CLI, the dashboard and reports.

Pick the language with ``language: zh`` in the config, ``--lang zh`` on the CLI,
or the ai_trading_agent_LANG environment variable. Agent reasons stay in English; every
heading, label, regime, setup and event name is translated.
"""

from __future__ import annotations

import os

LANGS = ("en", "zh")

M: dict[str, tuple[str, str]] = {
    # app
    "app.name": ("AI Trading Agent", ""),
    "app.tagline": ("Risk-aware AI trading agents for US stocks", "、 AI "),
    "disclaimer": ("Not financial advice. Paper trade first; live trading is at your own risk.",
                   "。；。"),
    # regimes
    "regime.RISK_ON": ("Risk-on: follow the trend", "："),
    "regime.NEUTRAL": ("Neutral: buy pullbacks, trim into strength", "：，"),
    "regime.UNCERTAIN": ("Uncertain: hold, no selling, buy only at strong support",
                         "：，"),
    "regime.RISK_OFF": ("Risk-off: hold, buy only quality dips", "：，"),
    "regime.short.RISK_ON": ("RISK-ON", ""),
    "regime.short.NEUTRAL": ("NEUTRAL", ""),
    "regime.short.UNCERTAIN": ("UNCERTAIN", ""),
    "regime.short.RISK_OFF": ("RISK-OFF", ""),
    # market panel
    "market.title": ("Market regime", ""),
    "market.vix": ("VIX (fear index)", "VIX "),
    "market.term": ("VIX / VIX3M", "VIX "),
    "market.fear_greed": ("Fear & greed (computed)", "（）"),
    "market.cnn": ("CNN Fear & Greed", "CNN "),
    "market.breadth": ("Sectors above EMA200", " EMA200 "),
    "market.trend": ("S&P 500 trend", " 500 "),
    "market.risk_score": ("Risk score (0 calm - 100 stress)", "（0  - 100 ）"),
    "market.event_risk": ("Event risk", ""),
    "market.vix_short": ("VIX", "VIX "),
    "market.term_short": ("VIX / VIX3M", "VIX "),
    "market.fg_short": ("Fear & greed", ""),
    "market.cnn_short": ("CNN F&G", "CNN "),
    "market.breadth_short": ("Breadth", ""),
    "market.risk_short": ("Risk score", ""),
    "market.why": ("Why", ""),
    "market.policy": ("What the agent does now", ""),
    "trend.up": ("up", ""),
    "trend.down": ("down", ""),
    "trend.mixed": ("mixed", ""),
    "fear.extreme fear": ("extreme fear", ""),
    "fear.fear": ("fear", ""),
    "fear.neutral": ("neutral", ""),
    "fear.greed": ("greed", ""),
    "fear.extreme greed": ("extreme greed", ""),
    "fear.n/a": ("n/a", ""),
    # events
    "events.title": ("Upcoming macro events", ""),
    "events.date": ("Date", ""),
    "events.event": ("Event", ""),
    "events.time": ("Time", ""),
    "events.impact": ("Impact", ""),
    "events.in": ("In (trading days)", "（）"),
    "events.estimated": ("estimated", ""),
    "event.FOMC": ("FOMC rate decision", " (FOMC)"),
    "event.CPI": ("CPI inflation", "CPI "),
    "event.NFP": ("Jobs report (NFP)", ""),
    "event.PPI": ("PPI producer prices", "PPI "),
    "event.PCE": ("PCE inflation", "PCE "),
    "event.GDP": ("GDP release", "GDP "),
    "event.OPEX": ("Quarterly options expiry", ""),
    # signals
    "scan.title": ("Signals", ""),
    "col.symbol": ("Symbol", ""),
    "col.action": ("Action", ""),
    "col.conviction": ("Conviction", ""),
    "col.setups": ("Setups", ""),
    "col.reason": ("Reason", ""),
    "col.price": ("Price", ""),
    "col.qty": ("Qty", ""),
    "col.value": ("Value", ""),
    "col.tag": ("Type", ""),
    "col.status": ("Status", ""),
    "col.weight": ("Weight", ""),
    "col.gain": ("Gain", ""),
    "col.days": ("Days held", ""),
    "col.sector": ("Sector", ""),
    "col.metric": ("Metric", ""),
    "col.strategy": ("Strategy", ""),
    "col.benchmark": ("SPY buy & hold", "SPY "),
    "action.BUY": ("BUY", ""),
    "action.SELL": ("SELL", ""),
    "action.HOLD": ("HOLD", ""),
    "setup.ema50_support": ("EMA50 pullback", " EMA50"),
    "setup.ema100_support": ("EMA100 support", "EMA100 "),
    "setup.ema200_support": ("EMA200 major support", "EMA200 "),
    "setup.mean_reversion": ("Mean reversion", ""),
    "setup.deep_mean_reversion": ("Deep oversold", ""),
    "setup.quality_dip": ("Quality dip (earnings OK)", "（）"),
    "setup.trend_breakout": ("Trend breakout", ""),
    "setup.trend_continuation": ("Trend continuation", ""),
    "setup.call_pullback": ("Call on a pullback", ""),
    "setup.cash_secured_put": ("Cash-secured put", ""),
    "setup.covered_call": ("Covered call", ""),
    "setup.option_exit": ("Option exit", ""),
    "setup.momentum": ("Momentum leader", ""),
    "setup.rotation_exit": ("Rotation exit", ""),
    "setup.donchian_breakout": ("55-day breakout", "55 "),
    "setup.donchian_exit": ("20-day low exit", " 20 "),
    "setup.bollinger_dip": ("Below the lower band", ""),
    "setup.bollinger_exit": ("Back at the middle band", ""),
    "setup.fear_dca": ("Buying fear in steps", ""),
    "setup.greed_trim": ("Greed trim", ""),
    "setup.take_profit": ("Take profit", ""),
    "setup.trend_exit": ("Trend exit", ""),
    "setup.hard_stop": ("Hard stop", ""),
    "setup.thesis_break": ("Thesis break", ""),
    "tag.entry": ("new position", ""),
    "tag.tranche": ("add tranche", ""),
    "tag.take_profit": ("take profit", ""),
    "tag.trend_exit": ("trend exit", ""),
    "tag.hard_stop": ("hard stop", ""),
    "tag.thesis_break": ("thesis break", ""),
    "tag.cap_trim": ("trim overweight", ""),
    "tag.floor_restore": ("restore cash floor", ""),
    "tag.cash_management": ("T-bill cash", ""),
    "tag.treasury_rebalance": ("Treasury sleeve", ""),
    "tag.option_open": ("open option", ""),
    "tag.option_close": ("close option", ""),
    "tag.option_expiry": ("option expiry", ""),
    "tag.assignment": ("put assigned", ""),
    "tag.called_away": ("called away", ""),
    "scan.none": ("No signals today. Holding is a decision too.", "。。"),
    "scan.rejected": ("Filtered by the risk manager", ""),
    # plan / run
    "plan.title": ("Order plan", ""),
    "plan.none": ("No orders. The risk manager found nothing to do.", "：。"),
    "plan.blocked": ("Blocked by safety guards", ""),
    "plan.submitted": ("Submitted", ""),
    "plan.dry_run": ("Dry run: nothing was sent.", "：。"),
    "plan.confirm_live": ("Send these orders to your LIVE account?", "？"),
    "account.title": ("Account", ""),
    "account.equity": ("Equity", ""),
    "account.cash": ("Cash", ""),
    "account.cash_total": ("Cash + T-bills", " + "),
    "account.stocks": ("Stocks", ""),
    "account.treasury": ("Treasury sleeve", ""),
    "account.drawdown": ("Drawdown from peak", ""),
    "account.floor": ("Cash floor", ""),
    # backtest
    "bt.title": ("Backtest", ""),
    "bt.period": ("Period", ""),
    "bt.report_saved": ("Report saved to", ""),
    "bt.notes": ("Notes", ""),
    "bt.equity": ("Equity vs SPY", " vs SPY"),
    "bt.drawdown": ("Drawdown", ""),
    "bt.exposure": ("Stock exposure and cash", ""),
    "bt.monthly": ("Monthly returns", ""),
    "bt.trades": ("Trades", ""),
    "bt.compare": ("Strategy comparison", ""),
    "bt.rejections": ("Top reasons signals were filtered", ""),
    "bt.regimes": ("Time in each regime", ""),
    # misc
    "news.title": ("Cross-verified news", ""),
    "news.score": ("News score", ""),
    "news.status.confirmed": ("confirmed", ""),
    "news.status.primary": ("primary source", ""),
    "news.status.issuer": ("company release", ""),
    "news.denied": ("denied", ""),
    "news.denial": ("denial", ""),
    "news.status.unconfirmed": ("single source", ""),
    "news.status.opinion": ("opinion", ""),
    "news.flags": ("Red flags", ""),
    "news.sources": ("Sources", ""),
    "nh.title": ("Local news archive", ""),
    "nh.items": ("Items", ""),
    "nh.first": ("From", ""),
    "nh.last": ("To", ""),
    "nh.feeds": ("Sources", ""),
    "nh.added": ("New items", ""),
    "nh.empty": ("The archive is empty. Build it with: ai_trading_agent news-history build",
                 "，：ai_trading_agent news-history build"),
    "nh.asof": ("What a backtest sees at the close of {day}", " {day} "),
    "nh.none": ("Nothing was published in the lookback window before this close.",
                "。"),
    "nh.private": ("What you download or import stays on this machine (news.archive_dir), outside the repository.",
                   "（news.archive_dir），。"),
    "nh.bundle": ("Research headline files (your copy, not distributed with the package): {items} headlines for "
                  "{symbols} stocks, {first} to {last} ({feeds})",
                  "（，）：{symbols}  {items} ，{first}  {last}（{feeds}）"),
    "nh.no_bundle": ("No research headline files: they are licensed and are not distributed with the package. Put "
                     "your copy in ~/.ai_trading_agent/data/news (or ai_trading_agent_NEWS_DIR), or build your own: "
                     "docs/news-history.md",
                     "：，。 ~/.ai_trading_agent/data/news"
                     "（ ai_trading_agent_NEWS_DIR），：docs/zh/news-history.md"),
    "nh.bundled": ("From files", ""),
    "bt.news_off": ("No news for these symbols; this backtest runs without news.",
                    "，。"),
    "analyze.title": ("Analysis", ""),
    "analyze.technical": ("Technical", ""),
    "analyze.fundamental": ("Earnings quality", ""),
    "analyze.news": ("News", ""),
    "analyze.decision": ("Decision", ""),
    "analyze.earnings_in": ("Next earnings in", ""),
    "doctor.title": ("Environment check", ""),
    "halt.on": ("Trading halted. Run `ai_trading_agent resume` to re-enable.", "。 `ai_trading_agent resume` 。"),
    "halt.off": ("Trading re-enabled.", "。"),
}


def current_lang(explicit: str | None = None) -> str:
    lang = (explicit or os.environ.get("ai_trading_agent_LANG") or "en").lower()
    if lang.startswith("zh") or lang in ("cn", "chinese", ""):
        return "zh"
    return "en"


def t(key: str, lang: str = "en", **kw: object) -> str:
    pair = M.get(key)
    if pair is None:
        text = key.split(".", 1)[-1]
    else:
        text = pair[1] if lang == "zh" else pair[0]
    return text.format(**kw) if kw else text


def regime(name: str, lang: str = "en", short: bool = False) -> str:
    return t(f"regime.{'short.' if short else ''}{name}", lang)


def setup(name: str, lang: str = "en") -> str:
    return t(f"setup.{name}", lang) if f"setup.{name}" in M else name


def tag(name: str, lang: str = "en") -> str:
    return t(f"tag.{name}", lang) if f"tag.{name}" in M else name


def event(kind: str, lang: str = "en") -> str:
    return t(f"event.{kind}", lang) if f"event.{kind}" in M else kind