#!/bin/sh
set -eu
cd -- "$(dirname -- "$0")"
exec python3 desktop_mascot_linux.py "$@"
