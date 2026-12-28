#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."

python3 -m coverage run -m pytest "$@"
python3 -m coverage report
