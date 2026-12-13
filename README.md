# AI Trading Agent

**AI trading agent for US stocks.** One CLI that screens, scans, picks and
backtests — a stock scanner and a stock picker on top of a risk-aware trading
engine, with an MCP server so Claude Code, Cursor and Codex can drive it.

[**English**](README.md) | [**中文说明**](README_zh.md) | [**Website**](https://zeeekh35k.github.io/ai-trading-agent/)

```bash
pip install ai-trading-agent
ait screen --universe megacap --preset momentum -n 10
```

```
Stock scanner - momentum - top 8
+-----------------------------------------------------------------------------+
| # | Symbol | Score |   Close |    1d |    3m |    6m |   Vol |   DollarVol |
|---+--------+-------+---------+-------+-------+-------+-------+-------------|
| 1 | DIS    |  1.13 |  131.70 | -0.5% | 21.3% | 32.7% | 23.3% | $1,422,507,238 |
| 2 | V      |  0.94 |  429.40 | -0.3% | 14.6% | 33.7% | 22.7% | $2,887,456,102 |
| 3 | LLY    |  0.91 | 1374.86 |  0.4% | 20.9% | 21.7% | 30.6% | $4,435,823,901 |
+-----------------------------------------------------------------------------+
```

## What it does

| Command | What you get |
|---|---|
| `ait screen` | Stock screener: rank a US universe on momentum, trend, stability, liquidity and reversal |
| `ait scan` | Stock scanner: same engine, its own verb |
| `ait pick` | Stock picker: only the top N symbols, one per line |
| `ait regime` | Market regime: VIX, term structure, fear & greed, breadth, FOMC/CPI windows |
| `ait agents` | Paper-trading agents that run every trading day |
| `ait research` | Point-in-time 2026 dataset, look-ahead checks, strategy experiments |
| `ait mcp` | MCP server (stdio) for Claude Code, Cursor, Codex and any MCP client |

## Stock scanner presets

Five factor presets, all cross-sectional z-scores clipped at ±3:

| Preset | Weights |
|---|---|
| `momentum` | momentum 45 · trend 25 · liquidity 15 · stability 10 · reversal 5 |
| `quality` | stability 40 · liquidity 25 · trend 20 · momentum 15 |
| `reversal` | reversal 45 · liquidity 25 · stability 20 · trend 10 |
| `liquidity` | liquidity 55 · stability 20 · trend 15 · momentum 10 |
| `balanced` | momentum 25 · trend 20 · stability 20 · liquidity 20 · reversal 15 |

Filters are explicit, not hidden: minimum 30-day dollar volume (default $5M),
minimum price ($3), maximum annualised volatility (120%).

## AI stock prediction, without the look-ahead lie

Most "AI stock prediction" repos backtest on data the model could not have had
at the time. This one ships a point-in-time 2026 dataset and a look-ahead check
that fails the run if a feature reads a future row.

```bash
ait research bench --strategy risk_aware
ait research lookahead-check
```

## Risk first

Every order passes a sizing and guard layer before it reaches a broker: a cash
floor, sector caps, earnings windows, FOMC/CPI blackout days, and a per-position
volatility budget. The engine refuses to size a position it cannot guard.

## Brokers

Paper by default. Live adapters for Alpaca, Interactive Brokers, Schwab,
Tradier, tastytrade, Public, Futu/moomoo, Tiger and Longbridge — installed as
extras so the base package stays light.

```bash
pip install "ai-trading-agent[alpaca]"     # Alpaca
pip install "ai-trading-agent[ibkr]"       # Interactive Brokers
pip install "ai-trading-agent[all]"        # every adapter
```

## MCP server

```bash
ait mcp
```

```json
{
  "mcpServers": {
    "ai-trading-agent": { "command": "ait", "args": ["mcp"] }
  }
}
```

Works with Claude Code, Cursor, Codex, Gemini CLI and any stdio MCP client.

## Data

`yfinance` for prices by default — no vendor key, no account. Finviz, RSS and
SEC EDGAR for news, cross-verified before a headline can move a position.

## Install

```bash
pip install ai-trading-agent
ait --help
```

Python 3.10+. Core dependencies: pandas, numpy, yfinance, requests, typer,
rich, pydantic, mcp.

## License

MIT. This is a derivative work — see [NOTICE](NOTICE) for the original project
and the list of modifications.
