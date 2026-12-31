# Security

## Threat model
| Threat | Mitigation |
| --- | --- |
| A website calling the localhost API | Same-origin check and `application/json` required on state changes; no cross-origin access by default |
| Another local web app using your models | No origin is trusted unless you set `NOTCENSORSHIP_DEV_ORIGIN` |
| DNS rebinding | Only `127.0.0.1` and `localhost` Host values are accepted |
| Clickjacking and cross-site embedding | `frame-ancestors 'none'`, `X-Frame-Options: DENY`, `Cross-Origin-Resource-Policy: same-origin` |
| Hostile model output | Rendered as text: no HTML, links or images, so a reply cannot run code or leak the chat; CSP `default-src 'self'` |
| Downloading from an unexpected server | Only Ollama library names and Hugging Face repositories are accepted |
| Oversized or runaway requests | 1 MB limit, strict schema, 30 chats and 30 downloads started per minute |
| Messages leaving the computer unnoticed | Warnings for a non-loopback Ollama URL and for cloud or remote models |

## Limits
- There is **no authentication**. The server binds to `127.0.0.1` only. Any local user or process can use it.
- **No content filtering.** The app passes text to and from the model unchanged.
- `0.0.0.0` is accepted only with `NOTCENSORSHIP_CONTAINER=1`, for use inside a container whose port is published on the host's loopback. Other containers on the same network can reach it.
- The conversation is stored **in plain text** in your browser's local storage. **New chat** erases it.
- A non-loopback `NOTCENSORSHIP_OLLAMA_URL` sends messages over the network; use HTTPS.

## Reporting a vulnerability
Do not open a public issue. Use **Security → Report a vulnerability** on the repository to send a private report, with steps to reproduce and no real secrets or personal data.

Only the latest release receives fixes.
