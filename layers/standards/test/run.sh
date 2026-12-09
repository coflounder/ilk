#!/bin/sh
set -eu
export PYTHONDONTWRITEBYTECODE=1
suite=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
python3 -m unittest discover -s "$suite" -p 'test_*.py' -v
