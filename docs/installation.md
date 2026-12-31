# Installation

## Requirements
- [Ollama](https://ollama.com/download) for Windows, macOS or Linux
- Python 3.11+
- Node.js 24 and npm, only to build from source
- Memory: at least the download size of the model you use. `qwen2.5:0.5b` (0.4 GB) runs on a CPU.

## Develop (Windows, PowerShell)
```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
npm --prefix frontend ci
npm --prefix frontend run build
.\.venv\Scripts\notcensorship
```
On Linux and macOS use `.venv/bin/` in place of `.venv\Scripts\`.

For live reload, run `notcensorship --no-browser` in one terminal and `npm --prefix frontend run dev` in another, then open http://127.0.0.1:5173. The dev server proxies the API.

## Build a release
```bash
npm --prefix frontend run build
python -m pip install build
python -m build
python launchers/bundle.py dist bundle
```
`dist/` holds the wheel and source archive. `bundle/` holds the zip with the start scripts.

## Command
`notcensorship [--port 8765] [--no-browser] [--version]`, or `python -m notcensorship`.

## Environment
See [.env.example](../.env.example). `.env` files are not loaded automatically.

## Docker (not tested locally)
`docker compose up --build` publishes on `127.0.0.1:8765` and reaches the host's Ollama at `host.docker.internal:11434`. On Linux, Ollama must also listen on the Docker bridge (`OLLAMA_HOST`); do not expose it to untrusted networks.
