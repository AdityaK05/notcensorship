# Contracts

Source of truth. !Censorship (package `notcensorship`) is a stateless local bridge between a browser chat and Ollama.

## Pages
- `#/` (Chat): the home page, a conversation with the selected model.
- `#/settings`: model type, model and size pickers, download, temperature and optional instructions.

## Browser storage
The server stores nothing.
- `notcensorship.settings`: {model, temperature (0-2, default 0.7), instructions (<=8000)}
- `notcensorship.chat`: [{role: user|assistant, content, thinking?, stats?, error?}]

The model catalog is static data in `frontend/src/catalog.ts`. Any other name can be typed.

## REST API
| Method and path | Body | Success |
| --- | --- | --- |
| GET /health | | {status, version, ollama: {reachable, url, loopback, version?, error?}} |
| GET /api/models | | [{name, size, remote}]; `remote` means Ollama forwards prompts to another host |
| POST /api/pull | {name} | NDJSON stream |
| POST /api/chat | {model, messages, temperature} | NDJSON stream |

- **name** (pull): `model[:tag]`, `namespace/model[:tag]` or `hf.co/user/repo[:quant]`. No other hosts.
- **model** (chat): 1-200 characters without whitespace.
- **messages**: 1-200 of {role: system|user|assistant, content (1-200000)}. Sent to Ollama unchanged. The server adds no prompt and filters nothing.
- **temperature**: 0-2, default 0.7.

Unknown fields are rejected.

## Streams
One JSON object per line (`application/x-ndjson`).
- Chat: `{"type":"token","content":str,"thinking":str}`, then `{"type":"done","tokens":int|null,"seconds":float|null,"reason":str|null}`.
- Pull: `{"type":"progress","status":str,"completed":int|null,"total":int|null}`, then `{"type":"done"}`.
- Failure after the stream started: `{"type":"error","code":str,"message":str}`, then the stream ends.
- Closing the request stops generation or the download.

Failures before the stream starts return `{"error":{"code","message","details"}}` with 400 (rejected request, missing model), 422, 429, 503 (Ollama) or 500.

## CLI
`notcensorship [--port 8765] [--no-browser] [--version]` serves the app and opens the browser.
Exit codes: 0 success, 1 port in use, 2 usage.

## Security
- Binds 127.0.0.1 only. Host and Origin are checked; state-changing requests require `Content-Type: application/json`.
- No cross-origin access.
- Request bodies are limited to 1 MB; chat and pull to 30 starts per minute each (429 with Retry-After).
- Model output is untrusted text and is never rendered as HTML, links or images.

## Environment
`NOTCENSORSHIP_OLLAMA_URL` (default `http://127.0.0.1:11434`) points at another Ollama server.

The built web app lives in `src/notcensorship/static` and is included in the wheel.
