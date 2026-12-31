# Contributing

## Setup
Follow [installation](docs/installation.md), then install the test tools:

```bash
pip install -e ".[dev]"
npm --prefix frontend ci
npm --prefix frontend run build
```

## Before opening a pull request
```bash
ruff check .
ruff format --check .
python -m pytest -q -rs
npm --prefix frontend run build
```
Tests marked `real` need Ollama with a model. The browser test also needs `pip install -e ".[e2e]"` and Microsoft Edge, or another browser named in `NOTCENSORSHIP_E2E_CHANNEL`. A skipped test is not a passing test: say in the pull request what you ran.

## Rules
- [docs/architecture.md](docs/architecture.md) is the source of truth for contracts. Change it first, then the code, then the frontend types.
- Logic for talking to models belongs in `src/notcensorship/providers`.
- Model output is untrusted text. Never execute it or render it as HTML.
- Keep the server on loopback. Do not add a trusted origin or host without discussing it in an issue.
- No fake inference outside tests. The test double lives in `tests/conftest.py`.
- A new catalog entry must exist in the Ollama registry, with its real download size and licence.
- A bug fix comes with a test that fails without it.
- Report security problems privately, as described in [SECURITY.md](SECURITY.md).
