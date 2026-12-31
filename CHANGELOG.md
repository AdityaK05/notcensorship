# Changelog

This project follows [Semantic Versioning](https://semver.org). While the version is 0.x, minor releases may change contracts.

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
