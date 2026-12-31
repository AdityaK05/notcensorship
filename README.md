# !Censorship

A private Windows desktop chat app for open models running on your own computer with [Ollama](https://ollama.com). Two pages: **Chat** and **Settings**.

![A reply in the chat page](docs/images/chat.png)

- Streaming chat with stop, try again, copy and code blocks. Several chats, each exportable as Markdown.
- Attach text files to any model, and images to [vision models](#files-and-images).
- Choose a model by type, name and size from a built-in catalog, or type any Ollama or Hugging Face GGUF name. Download, update and delete models from the app.
- No content filter and no prompt of its own. The model's built-in prompt is left out unless you turn it on.
- Your chats and settings stay on this computer.

![The settings page](docs/images/settings.png)

[Install](#install) · [Files and images](#files-and-images) · [Keeping models current](#keeping-models-current) · [Content filtering](#content-filtering) · [Privacy and security](#privacy-and-security) · [Troubleshooting](#troubleshooting) · [Browser mode](#browser-mode) · [Development](#development) · [Architecture and API](#architecture-and-api) · [Changelog](CHANGELOG.md)

## Install

You need 64-bit Windows 10 (1809 or newer) or Windows 11. Python, Node.js and a web browser are not needed.

1. Download `NotCensorship-Setup-<version>.exe` from [Releases](https://github.com/AdityaK05/notcensorship/releases) and run it.
2. The installer is not code-signed, so Windows SmartScreen may warn you. Choose **More info**, then **Run anyway**.
3. The models run in [Ollama](https://ollama.com/download). If it is missing, setup offers to download it (about 2 GB) and runs it only if Ollama signed it.
4. Start **!Censorship** from the Start menu, pick a model in **Settings**, then chat. The app starts Ollama if it is installed but not running.

It installs for your account without administrator rights (you can choose all users). If the Microsoft Edge WebView2 Runtime is missing, which is rare, setup downloads it from Microsoft.

**Upgrade:** run the newer installer. **Uninstall:** Windows Settings > Apps > Installed apps > !Censorship. It asks whether to delete your chat, settings and logs, kept in `%LOCALAPPDATA%\NotCensorship`. Ollama and its models are not touched.

**Silent install:** `NotCensorship-Setup-<version>.exe /VERYSILENT /SUPPRESSMSGBOXES /CURRENTUSER`

**Check a download** (optional, with the [GitHub CLI](https://cli.github.com)): this confirms the file was built by this repository's release workflow.

```powershell
gh attestation verify NotCensorship-Setup-<version>.exe -R AdityaK05/notcensorship
```

A model needs at least as much free memory as its download size. `qwen2.5:0.5b` (0.4 GB) runs on a CPU. Model licenses differ, and some forbid commercial use.

## Files and images

Use the paperclip, paste, or drop files on the message box.

- **Text files** (code, Markdown, CSV, JSON and other plain text, up to 90,000 characters per message) are placed in your message, so any model can read them.
- **Images** (PNG, JPEG, WebP, GIF, BMP; up to 4 per message) need a vision model, such as Moondream or LLaVA in the **Vision** group. They are resized to at most 1568 pixels and re-encoded, which drops camera and location data.
- PDF, audio and video are not supported.

A model reads only so much of a chat at once, its **context length**. When a chat is longer, the app says that older messages were left out. Raise **Context length** in Settings; a larger value needs more memory.

## Keeping models current

**The app does not train models, and no setting makes a model learn new facts.** A model knows nothing newer than the data its publisher trained it on.

What it can do is fetch the newest version a publisher has released under the same model name: **Settings > Installed models > Update models now**, or turn on the weekly automatic update (it runs while the app is open). Updates can be large downloads. For newer knowledge, pick a newer model, or attach a file with the facts to your message.

**The app itself** can check GitHub once a day for a new version (**Settings > About**, off by default). It shows a link; you choose whether to install.

## Content filtering

These are all the places that can shape or restrict a reply:

| Layer | Effect | Can you turn it off? |
| --- | --- | --- |
| !Censorship, window and local server | No filter or moderation. Requests are only checked for shape and size | Nothing to turn off |
| Your **Instructions** | Sent as the system message | Yes: leave it empty |
| The model's built-in system prompt (Modelfile `SYSTEM`) | Ollama adds it to any chat that has no system message | **Yes, off by default.** The app sends an empty system message in its place. **Settings > Filtering** shows the text and can turn it back on |
| Example turns in the model (Modelfile `MESSAGE`) | Ollama puts them before every chat | Not from the app. Settings shows them; [make a copy](#changing-what-a-model-ships-with) without them |
| Chat template or built-in renderer | Formats the conversation. Some contain fixed text, such as a default prompt | Not from the app. A template can be replaced in a copy; a renderer built into Ollama cannot |
| Earlier turns in the chat | A refusal stays in context and tends to be repeated | Yes: **New chat** or **Try again** |
| Creativity (temperature) | Changes variety, not permission | Not a filter |
| Ollama itself | For local models it applies the template and runs the model; it has no moderation step | Nothing to turn off |
| **Model weights** (safety training) | The model refuses or hedges by itself | **No.** No prompt setting or app option removes it. You can choose another model, such as the community **Fewer refusals** group, which declines less often but is not guaranteed to comply |
| **Remote and cloud models** | The provider runs the model and applies its own rules and logging | **No.** The app warns you when messages leave this computer |
| Hosting sites (Ollama library, Hugging Face) | Decide which models they publish, and may require acceptance of terms | No. Downloads are limited to these two |

Models can state false things confidently. You are responsible for how you use the output.

### Changing what a model ships with

```powershell
ollama show --modelfile NAME > Modelfile
# Edit or delete the SYSTEM, MESSAGE or TEMPLATE entries
ollama create my-copy -f Modelfile
```

The copy shares the original's weights, so it takes almost no extra disk space. Choose it in **Settings > Already on this computer**.

## Privacy and security

With the default settings, messages go only to Ollama on this computer. The app warns when that is not true: a remote `NOTCENSORSHIP_OLLAMA_URL`, or an Ollama cloud or remote model.

The internet is used only to download or update models (Ollama contacts ollama.com or Hugging Face), to check GitHub for a new app version if you turn that on, and by setup if it has to download WebView2 or Ollama.

| Threat | Mitigation |
| --- | --- |
| A website or another local web app calling the API | No cross-origin access; state changes need the same origin and `application/json` |
| DNS rebinding | Only `127.0.0.1` and `localhost` Host values are accepted |
| Clickjacking and cross-site embedding | `frame-ancestors 'none'`, `X-Frame-Options: DENY`, `Cross-Origin-Resource-Policy: same-origin` |
| Hostile model output | Rendered as text: no HTML, links or images, so a reply cannot run code or leak the chat; CSP `default-src 'self'` |
| Downloading from an unexpected server | Only Ollama library names and Hugging Face repositories are accepted |
| Hostile or wrong files | Images must be real PNG or JPEG data; only text is read from other files |
| Oversized or runaway requests | 1 MB limit (25 MB for chats, which may hold images), strict schema, 30 chats and 30 downloads started per minute |

Limits:
- There is **no authentication**. The app listens on `127.0.0.1` only, and any user or program on this computer can use it. Do not expose it to a network.
- Chats are stored **in plain text** on this computer, images included. Deleting a chat removes it from the list.
- A non-loopback `NOTCENSORSHIP_OLLAMA_URL` sends messages over the network; use HTTPS.
- Only one reply is generated at a time.

To report a vulnerability, see [SECURITY.md](SECURITY.md).

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| "Ollama is not running" | Install and open Ollama, or run `ollama serve`. Check `NOTCENSORSHIP_OLLAMA_URL` |
| "That model is not installed" | Download it in Settings |
| "Older messages were left out" | Raise **Context length** in Settings, or start a new chat |
| "cannot see images" | Choose a model in the **Vision** group, or remove the image |
| "model requires more system memory" | Choose a smaller size, or close other programs |
| A download fails | Check free disk space and your connection, then download again; Ollama resumes it |
| A certificate error while downloading | A proxy is inspecting TLS. Ask your administrator to trust its certificate; do not disable verification |
| The first reply is slow | The model is loading into memory. Later replies start faster |
| "Cut off at the length limit" | Ask it to continue |
| "Too many requests" | Wait for the time shown; the limit is 30 messages per minute |
| "Another program is using port 47615" | Close that program, then start the app again |
| The app shows an error and closes | Read `%LOCALAPPDATA%\NotCensorship\logs\app.log` |
| The model still refuses | See [Content filtering](#content-filtering): refusals trained into the weights cannot be switched off |

## Browser mode

The same app can run in your browser on Windows, macOS or Linux. It needs Python 3.11+, and the wheel from [Releases](https://github.com/AdityaK05/notcensorship/releases):

```bash
pipx install ./notcensorship-<version>-py3-none-any.whl
notcensorship
```

`notcensorship [--port 8765] [--no-browser] [--version]`, or `python -m notcensorship`. Exit codes: 0 success, 1 port in use, 2 usage. The browser keeps its own chat and settings, separate from the desktop app. macOS and Linux are covered by the CI workflow but have not been tried by hand.

`NOTCENSORSHIP_OLLAMA_URL` (default `http://127.0.0.1:11434`) points either mode at another Ollama server.

## Development

Needs Python 3.11+, Node.js 24 and, for the installer, Python 3.14+ and [Inno Setup 6](https://jrsoftware.org/isdl.php). On Windows, in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,desktop,e2e]"
npm --prefix frontend ci
npm --prefix frontend run build
python -m notcensorship.desktop   # or: notcensorship, for browser mode
```

For live reload, run `notcensorship --no-browser` in one terminal and `npm --prefix frontend run dev` in another, then open http://127.0.0.1:5173. The dev server proxies the API.

### Checks

```powershell
ruff check .
ruff format --check .
python -m pytest -q -rs
npm --prefix frontend run build
```

The UI tests run against `tests/fake_ollama.py`, a stand-in for Ollama's API, so they need no model. Tests marked `real` need Ollama with a model. The UI tests need `pip install -e ".[e2e]"` and Microsoft Edge (or the browser named in `NOTCENSORSHIP_E2E_CHANNEL`). A skipped test is not a passing test: say in the pull request what you ran.

`tests/test_desktop.py` drives the desktop window from source; set `NOTCENSORSHIP_TEST_OLLAMA=real` to use your own Ollama. To test the installer too, point it at a built setup file; it installs, drives and uninstalls the app, and from an elevated terminal also repeats this as an all-users install:

```powershell
.\installer\build.ps1   # writes dist\NotCensorship-Setup-<version>.exe
$env:NOTCENSORSHIP_INSTALLER = (Resolve-Path dist\NotCensorship-Setup-*.exe).Path
python -m pytest tests/test_desktop.py -q -rs
```

`build.ps1` uses `python`; set `$env:PYTHON` to another 3.14+ interpreter if needed. The desktop test opens a WebView2 debugging port while it runs. From an elevated terminal this takes a temporary `HKLM` policy value, which the test removes afterwards.

### Release

1. Raise the version in `pyproject.toml` and `src/notcensorship/__init__.py`, and add a [CHANGELOG.md](CHANGELOG.md) entry.
2. Push, wait for CI, then `gh release create vX.Y.Z`. The release workflow attaches the installer and the wheel, with build provenance.
3. If a release has no files, check the run: after a runner shortage, `gh run rerun <run-id> --failed` finishes it.

### Contribution rules

- The [Architecture and API](#architecture-and-api) section is the source of truth for contracts. Change it first, then the code, then the frontend types.
- Logic for talking to models belongs in `src/notcensorship/providers`.
- Model output is untrusted text. Never execute it or render it as HTML.
- Keep the server on loopback. Do not add a trusted origin or host without discussing it in an issue.
- No fake inference outside tests. The test doubles live in `tests/conftest.py` and `tests/fake_ollama.py`.
- A new catalog entry must exist in the Ollama registry, with its real download size and license.
- A bug fix comes with a test that fails without it.

## Architecture and API

```mermaid
flowchart LR
    W[Desktop window: WebView2] --> S
    B[Browser mode] --> S
    S[Local server: FastAPI on 127.0.0.1] --> O[Ollama] --> M[Model]
```

| Path | Contents |
| --- | --- |
| `src/notcensorship/desktop.py` | Desktop app: single instance, starting Ollama, server thread, WebView2 window, log file |
| `src/notcensorship/cli.py` | Browser mode |
| `src/notcensorship/server.py` | Port binding and HTTP server shared by both |
| `src/notcensorship/api` | `chat`, `models` and `system` routes, request checks, static files |
| `src/notcensorship/providers` | Ollama and GitHub releases connectors |
| `frontend` | React pages, built into `src/notcensorship/static` |
| `installer` | PyInstaller recipe, Inno Setup script and build script |

The server stores nothing. The window and browser keep settings in local storage (`notcensorship.settings`: {model, temperature (0-2, default 0.7), instructions (<=8000), modelPrompt, contextLength (0 = automatic), updateModels, modelsUpdated, checkForUpdates}) and chats in IndexedDB (database `notcensorship`, store `conversations`: {id, title, updated, turns: [{id, role, content, images?, files?, thinking?, stats?, error?, stopped?, truncated?}]}). The desktop app uses port 47615, fixed because storage belongs to the address. The model catalog is static data in `frontend/src/catalog.ts`. Pages: `#/` (Chat) and `#/settings`.

### REST API

| Method and path | Body or query | Success |
| --- | --- | --- |
| GET /health | | {status, version, ollama: {reachable, url, loopback, version?, error?}} |
| GET /api/models | | [{name, size, remote}]; `remote` means Ollama forwards prompts to another host |
| GET /api/models/info | ?model= | {system, messages: [{role, content}], vision, context_length} |
| POST /api/pull | {name} | NDJSON stream |
| POST /api/models/update | {} | NDJSON stream: pulls every local model again |
| POST /api/delete | {model} | {deleted} |
| POST /api/chat | {model, messages, temperature, builtin_prompt, context_length?} | NDJSON stream |
| GET /api/update | | {current, latest, newer, url} from the latest GitHub release |

- **name** (pull): `model[:tag]`, `namespace/model[:tag]` or `hf.co/user/repo[:quant]`. No other hosts.
- **model**: 1-200 characters without whitespace.
- **messages**: 1-200 of {role: system|user|assistant, content (<=200000), images? (<=4 base64 PNG or JPEG, <=5 MB each)}, each with content or an image. Forwarded unchanged.
- **temperature**: 0-2, default 0.7.
- **builtin_prompt**: default false. When false and the first message is not a system message, the server puts an empty system message first, so Ollama does not add the model's own. It adds nothing else.
- **context_length**: 2048-1048576, sent as `num_ctx`; omitted, Ollama decides. The server asks Ollama without truncation first; if the chat does not fit, it asks again and reports `truncated`.

Unknown fields are rejected. Request bodies are limited to 1 MB (25 MB for chat); chat, and pull and update together, to 30 starts per minute (429 with Retry-After).

Streams are one JSON object per line (`application/x-ndjson`):
- Chat: `{"type":"token","content":str,"thinking":str}`, then `{"type":"done","tokens":int|null,"seconds":float|null,"reason":str|null,"truncated":bool}`.
- Pull: `{"type":"progress","status":str,"completed":int|null,"total":int|null}`, then `{"type":"done"}`.
- Update: the pull progress events with `model`, then `{"type":"done","checked":int,"updated":[str],"failed":[{model,message}]}`.
- Failure after the stream started: `{"type":"error","code":str,"message":str}`, then the stream ends.
- Closing the request stops generation or the download.

Failures before the stream starts return `{"error":{"code","message","details"}}` with 400 (rejected request, missing model), 422, 429, 503 (Ollama or GitHub) or 500.

## License

[MIT](LICENSE). Models have their own licenses. The installer includes the license texts of the components it bundles, in the `_internal` folder of the installed app.
