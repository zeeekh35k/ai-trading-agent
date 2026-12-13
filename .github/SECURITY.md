# Security

Please report vulnerabilities privately through GitHub's "Report a vulnerability" button (Security tab), not in a public issue. Include steps to reproduce and the version (`ai_trading_agent version`).

Scope that matters most: anything that could place an order the user did not intend (bypassing the paper/live switches, the guards or the kill switch), leak API keys, or let third-party text (news, filings, LLM output) change orders beyond the documented bounds.
