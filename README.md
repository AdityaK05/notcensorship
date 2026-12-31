# !Censorship

A private desktop chat app for open AI models that run on your own computer with [Ollama](https://ollama.com).

![The chat window](docs/images/chat.png)

- Streaming chat with several saved conversations and Markdown export.
- Attach text files to any model, and images to vision models.
- Download, update and delete models from the app.
- No content filter and no hidden prompt of its own.
- Chats and settings stay on your computer.

## Install

Requires 64-bit Windows 10 (1809 or newer) or Windows 11.

1. Download `NotCensorship-Setup-<version>.exe` from [Releases](https://github.com/AdityaK05/notcensorship/releases/latest) and run it.
2. The installer is not code-signed. If Windows SmartScreen appears, choose **More info**, then **Run anyway**.
3. If Ollama is missing, setup offers to install it.

Running a newer installer upgrades the app and keeps your chats. Uninstall it from **Windows Settings > Apps**.

To confirm a download came from this repository: `gh attestation verify <file> -R AdityaK05/notcensorship`

## Use

1. Open **!Censorship** and go to **Settings**.
2. Pick a model and select **Download and use**. You need at least as much free memory as the download size.
3. Go to **Chat** and type. Use the paperclip to attach files or images.

| Setting | What it does |
| --- | --- |
| Creativity, Instructions | Shape how the model replies |
| Context length | How much of a long chat the model can read |
| Installed models | Update or delete models, by hand or weekly |
| About | Check for new versions of the app (off by default) |

Updating a model fetches its publisher's latest release. The app does not train models, so for current facts attach a file or choose a newer model.

## Content filtering

| Restriction | Can you remove it? |
| --- | --- |
| Filtering by this app | There is none |
| The model's built-in system prompt | Yes. It is left out by default (**Settings > Filtering**) |
| Text fixed in a model's template or example messages | Only with your own copy of the model (`ollama create`) |
| Refusals trained into the model's weights | No. Try a different model |
| Rules of a remote or cloud model provider | No. The app warns you when messages leave your computer |

You are responsible for how you use the output. Models can state false things confidently.

## Privacy and security

Messages go only to Ollama on your computer, unless you choose a remote server or cloud model. The internet is used to download models and, if you enable it, to check for app updates.

The app listens on `127.0.0.1` only and has no login, so other users of the same computer can reach it. Chats are stored unencrypted. Report security problems privately through the repository's **Security** tab.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| "Ollama is not running" | Open Ollama, or install it from [ollama.com](https://ollama.com/download) |
| "Older messages were left out" | Raise **Context length**, or start a new chat |
| Not enough memory | Choose a smaller model |
| The app closes with an error | See `%LOCALAPPDATA%\NotCensorship\logs\app.log` |

## Browser mode

On macOS, Linux or Windows with Python 3.11+, install the `.whl` file from Releases:

```bash
pipx install ./notcensorship-<version>-py3-none-any.whl
notcensorship
```

## Architecture

```mermaid
flowchart LR
    UI[React interface] --> S[Local server: FastAPI] --> O[Ollama] --> M[Model]
    D[Desktop window: WebView2] -. hosts .-> UI
```

| Folder | Role |
| --- | --- |
| `frontend` | React and TypeScript interface; chats are kept in IndexedDB |
| `src/notcensorship/api` | Validates requests and streams replies; stores nothing |
| `src/notcensorship/providers` | Connects to Ollama and checks GitHub for releases |
| `src/notcensorship/desktop.py` | Desktop window, single instance, starting Ollama |
| `installer` | PyInstaller and Inno Setup packaging |
| `tests` | API, browser and desktop tests, with a fake Ollama |

## Development

Needs Python 3.11+ and Node.js 24.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev,desktop,e2e]"
npm --prefix frontend ci
npm --prefix frontend run build
python -m notcensorship.desktop
```

Before a pull request, run `ruff check .`, `ruff format --check .` and `python -m pytest`.

The installer needs Python 3.14+ and [Inno Setup 6](https://jrsoftware.org/isdl.php): run `.\installer\build.ps1`. To release, raise the version in `pyproject.toml` and `src/notcensorship/__init__.py`, push, then publish a GitHub release tagged `v<version>`; the files are built and attached automatically.

## License

[MIT](LICENSE). Each model has its own license.
