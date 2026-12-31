"""Zip the built wheel with the start scripts.

python launchers/bundle.py [wheel_folder] [output_folder]
"""

import sys
import zipfile
from pathlib import Path

README = """!Censorship: chat with open models on your own computer.

1. Install Ollama (https://ollama.com/download) and Python 3.11 or newer.
2. Windows: double-click start.cmd
   macOS and Linux: run  sh start.sh
3. Your browser opens. Choose a model in Settings, then chat.

To update, delete the .notcensorship folder and replace the .whl file.
"""

here = Path(__file__).resolve().parent
dist = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "bundle")
wheel = max(dist.glob("notcensorship-*.whl"), key=lambda p: p.stat().st_mtime)
out.mkdir(parents=True, exist_ok=True)
target = out / f"NotCensorship-{wheel.name.split('-')[1]}.zip"

with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
    bundle.write(wheel, wheel.name)
    bundle.writestr("README.txt", README)
    for script, newline in (("start.cmd", "\r\n"), ("start.sh", "\n")):
        text = (here / script).read_text(encoding="utf-8")
        info = zipfile.ZipInfo(script, date_time=(2026, 1, 1, 0, 0, 0))
        info.external_attr = 0o100755 << 16  # Keep start.sh runnable after unzipping.
        info.compress_type = zipfile.ZIP_DEFLATED
        bundle.writestr(info, text.replace("\n", newline))
print(f"Wrote {target}")
