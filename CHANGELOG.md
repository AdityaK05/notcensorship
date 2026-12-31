# Changelog

This project follows [Semantic Versioning](https://semver.org). While the version is 0.x, minor releases may change contracts.

## 0.3.0 (2026-12-31)
- Attach text files, and images for vision models. A Vision group is in the model catalog.
- Several chats with history and Markdown export. The chat from earlier versions is carried over.
- Context length setting, and a notice when a chat is too long for the model to read in full.
- Delete installed models, and update them by hand or weekly.
- Optional daily check for a new app version.
- The app starts Ollama when it is installed but not running; setup offers to download it, and runs it only if Ollama signed it.
- The installer ships Python 3.14 instead of 3.11.9, which no longer received Windows security releases.
- Fixed: after an upgrade the window could keep showing the previous version's page.
- API: `/api/models/builtin` became `/api/models/info`; new `/api/delete`, `/api/models/update` and `/api/update`.
- The repository was renamed to `notcensorship`.

## 0.2.1 (2026-12-31)
- Release files carry build provenance you can check with `gh attestation verify`.
- The installer is now also tested as an all-users install.
- No changes to the app itself.

## 0.2.0 (2026-12-31)
- Windows desktop app with its own window, installed and removed by a setup program.
- The model's built-in system prompt is now left out by default; Settings shows it and can turn it back on. Before, Ollama added it silently.
- New `GET /api/models/builtin` endpoint and `builtin_prompt` chat field.
- Documentation merged into the README. The one-click zip and start scripts are replaced by the installer; browser mode is installed from the wheel.

## 0.1.1 (2026-12-31)
- Removed Docker support and the `NOTCENSORSHIP_DEV_ORIGIN` and `NOTCENSORSHIP_STATIC_DIR` settings.
- Removed unused social preview files.

## 0.1.0 (2026-12-31)
- First release of !Censorship.
- Chat page with streaming replies, stop, try again and code blocks.
- Settings page with model type, name and size pickers, and in-app download.
- No added filter or hidden prompt; optional instructions and creativity.
- One-click start scripts for Windows, macOS and Linux.
- Warnings for remote Ollama endpoints and cloud models.
- Loopback-only server with Host, Origin, size and rate checks.
