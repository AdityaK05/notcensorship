# !Censorship

A private chat app for open models running on your own computer with [Ollama](https://ollama.com). Two pages: **Chat** and **Settings**.

![A reply in the chat page](docs/images/chat.png)

## What it does
- Streaming chat with stop, try again, copy and code blocks.
- Choose a model by type, name and size from 99 listed versions, or type any Ollama or Hugging Face GGUF name. Download it from the app.
- Adds no filter and no hidden prompt. Your messages reach the model as you wrote them. Instructions and creativity are optional settings.
- Keeps nothing on the server. The conversation and settings stay in your browser.

![The settings page](docs/images/settings.png)

## About filtering
!Censorship does not censor anything, but each model keeps the behavior it was trained with, and many decline some requests. The **Fewer refusals** group lists community fine-tunes that decline less often. No model knows everything, and all of them can state false things confidently. You are responsible for how you use the output.

## Get started
You need [Ollama](https://ollama.com/download) and [Python](https://www.python.org/downloads/) 3.11 or newer.

**From a release zip:** download `NotCensorship-<version>.zip` from [Releases](https://github.com/AdityaK05/-Censored/releases), unzip it, then double-click `start.cmd` on Windows, or run `sh start.sh` on macOS and Linux. The first run downloads the Python dependencies.

**With pipx** (using the wheel from the zip):
```bash
pipx install ./notcensorship-0.1.0-py3-none-any.whl
notcensorship
```

**From source** (also needs Node.js 24):
```bash
git clone https://github.com/AdityaK05/-Censored.git notcensorship
cd notcensorship
npm --prefix frontend ci
npm --prefix frontend run build
pip install .
notcensorship
```

Your browser opens at http://127.0.0.1:8765. Pick a model in **Settings**, then chat.

## Privacy
With the default settings, messages go only to Ollama on this computer. The app warns when that is not true: a remote `NOTCENSORSHIP_OLLAMA_URL`, or an Ollama cloud or remote model. Downloading a model contacts ollama.com or Hugging Face.

## Limits
- No login. It listens on `127.0.0.1` only, and anyone with an account on this computer can use it. Do not expose it to a network.
- One conversation at a time, text only. No images or file uploads.
- Large models need a lot of memory: at least as much as their download size.
- Model licenses differ, and some forbid commercial use. Check before you rely on one.

Tested on Windows. macOS and Linux are covered by the CI workflow, which has not run yet.

## Documentation
[Installation](docs/installation.md) · [Troubleshooting](docs/troubleshooting.md) · [Contracts and API](docs/architecture.md) · [Security](SECURITY.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License
[MIT](LICENSE). Models have their own licenses.
