#!/bin/zsh
set -eu
cd "$(dirname "$0")"
PY="${JARVIS_V4_PYTHON:-$PWD/.venv/bin/python}"
[[ -x "$PY" ]] || PY="$HOME/Library/Application Support/Jarvis V4/runtime/bin/python"
[[ -x "$PY" ]] || PY="$HOME/Projects/Code/OpenJarvis-reference/.venv/bin/python"
if [[ ! -x "$PY" ]]; then echo 'OpenJarvis runtime missing; see README.'; exit 1; fi
"$PY" -B -m jarvis_v4.cli --doctor
"$PY" -B -m unittest discover -s tests -v
if [[ -d "$PWD/dist/Jarvis V4.app" ]]; then
  /usr/bin/codesign --verify --verbose "$PWD/dist/Jarvis V4.app"
fi
