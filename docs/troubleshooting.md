# Troubleshooting

| Symptom | Fix |
| --- | --- |
| "Ollama is not running" | Install and open Ollama, or run `ollama serve`. Check `NOTCENSORSHIP_OLLAMA_URL` |
| "That model is not installed" | Download it in Settings |
| "model requires more system memory" | Choose a smaller size, or close other programs |
| A download fails | Check free disk space and your connection, then download again; Ollama resumes it |
| A certificate error while downloading | A proxy is inspecting TLS. Ask your administrator to trust its certificate; do not disable verification |
| The first reply is slow | The model is loading into memory. Later replies start faster |
| "Cut off at the length limit" | Ask it to continue |
| "Too many requests" | Wait for the time shown; the limit is 30 messages per minute |
| `port ... is in use` | !Censorship may already be running. Otherwise use `notcensorship --port 8766` |
| `/` returns `not_found` | The web app is not built: `npm --prefix frontend ci`, then `npm --prefix frontend run build` |
| `bad_host` | Use `127.0.0.1` or `localhost` in the address |
| The conversation disappeared | It is stored per browser and address. Private windows do not keep it |
