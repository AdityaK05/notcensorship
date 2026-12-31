#!/bin/sh
set -eu
cd "$(dirname "$0")"
app=.notcensorship

if [ ! -x "$app/bin/notcensorship" ]; then
  ls notcensorship-*.whl >/dev/null 2>&1 || {
    echo 'The !Censorship .whl file must be next to this script.'
    exit 1
  }
  py=""
  for candidate in python3 python; do
    if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
      py=$candidate
      break
    fi
  done
  [ -n "$py" ] || {
    echo '!Censorship needs Python 3.11 or newer: https://www.python.org/downloads/'
    exit 1
  }
  echo 'Setting up !Censorship. This happens once and needs the internet...'
  trap 'rm -rf "$app"' EXIT
  "$py" -m venv "$app"
  "$app/bin/python" -m pip install --quiet notcensorship-*.whl
  trap - EXIT
fi

exec "$app/bin/python" -m notcensorship "$@"
