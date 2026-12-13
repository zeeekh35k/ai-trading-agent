# Changelog

## 0.1.0

First release of this derivative.

- Factor screener: `ai_trading_agent/screener.py` ranks a US universe on
  momentum, trend, stability, liquidity and reversal, with five published
  presets and explicit filters.
- New CLI verbs: `screen`, `scan-factors`, `pick`.
- English only: the Chinese documentation, the Chinese locale entries used by
  the site and every Chinese string in help output were removed. A separate
  `README_zh.md` covers Chinese readers.
- Removed the upstream project website, the public leaderboard, the changelog,
  the citation file, the MCP registry manifests, the devcontainer, the Makefile
  and the example directory.
- Package renamed from `riskaware` to `ai_trading_agent`.
- New six page keyword site under `site/`, deployed by GitHub Actions.
- Added `NOTICE` with the modification list required by the MIT license.

Derived from `risk-aware-trading-agents` (MIT, 2026).
