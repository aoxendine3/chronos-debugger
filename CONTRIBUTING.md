# Contributing to Chronos Swarm Debugger

Contributions, bug reports, and pull requests are welcome.

## Development Setup

1. Fork and clone the repository.
2. Create a new feature branch (do not commit directly to `main`).
3. Run the test suite before opening a pull request:

```bash
pytest tests/test_chronos_gauntlet.py -v
```

## Security & Secrets Hygiene

- Never commit `.env` files, API keys, OAuth `client_secret*.json` files, private keys (`*.pem`, `*.key`), or private prompt logs containing real credentials or personal data.
- Run a secret scanner (such as `gitleaks detect --redact`) locally before pushing.
- Any change to `index.html` or `integrations/` must keep `tests/test_chronos_gauntlet.py` passing.
