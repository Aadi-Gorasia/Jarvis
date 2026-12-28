#!/bin/zsh
set -eu
cd "$(dirname "$0")"
APP="$PWD/dist/Jarvis V4.app"
[[ -d "$APP" ]] || desktop/build.command
open "$APP"
