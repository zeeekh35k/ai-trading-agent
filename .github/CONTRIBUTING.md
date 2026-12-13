
Thanks for helping. Brokers, data sources, strategies, translations and bug reports are all welcome.



```bash
git clone https://github.com//ai-trading-agent
cd ai-trading-agent
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev,dashboard,llm]"
pytest                      # offline, about a minute
ruff check src tests
```


- Tests run offline. Mock HTTP for brokers and data sources (see `tests/test_brokers.py`); mark anything that needs the internet with `@pytest.mark.network`.
- The risk manager has the last word. A strategy or an LLM can suggest; it cannot bypass the cash floor, the caps or the regime rules.
- Paper first. Nothing may place a live order without `execution.mode: live`, `--live` and a confirmation.
- No secrets in code, tests, logs or screenshots. The pre-commit hook refuses API keys and tokens, credential files, files over 3 MB, and your home-folder path, login name and global git name or e-mail; run `python scripts/privacy_check.py --all` to check the whole tree.
- Keep user-facing text in both languages (`src/ai_trading_agent/i18n.py`, README / README_zh, docs / docs/zh).


1. In the PR, bump the version in `pyproject.toml` and `src/ai_trading_agent/__init__.py`, add its section to `CHANGELOG.md` and `docs/zh/CHANGELOG.md`, and update the version badge in both READMEs. `tests/test_version.py` fails if any of them disagree.
2. Merge it. When CI passes on main, `.github/workflows/release.yml` tags the commit `vX.Y.Z`, publishes a GitHub release whose notes are that changelog section, attaches the wheel, the source archive and the Claude Desktop extension (`.mcpb`), and pushes the Docker image `ghcr.io//ai-trading-agent` (tags `X.Y.Z`, `X.Y` and `latest`). After the PyPI upload it publishes `server.json` to the official MCP Registry (GitHub OIDC, no secret), so keep the `mcp-name` line at the top of `README.md` and the image label in `docker/Dockerfile`. Nothing else to do.
3. The upload to PyPI is on: the repository variable `PYPI_PUBLISH` is `true`, and the PyPI project trusts this workflow (trusted publisher: workflow `release.yml`, environment `pypi`). A version number can go to PyPI only once. To publish an existing release again, run the workflow by hand with its tag: `gh workflow run release.yml -f tag=vX.Y.Z` (add `-f rebuild_image=true` to push its Docker image again).


Subclass `ai_trading_agent.brokers.base.Broker`, implement `account`, `positions`, `quotes`, `place_order`, `cancel_order`, `open_orders` and `is_paper`, register it in `ai_trading_agent/brokers/__init__.py`, document it in `docs/brokers.md` and `docs/zh/brokers.md`, and add a mocked test.