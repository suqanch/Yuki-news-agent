#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
python_bin="${UNDP_PYTHON:-.venv/bin/python}"
if ! "$python_bin" -B -c 'import rich, httpx, scrapling' >/dev/null 2>&1; then
    printf '%s\n' 'Demo dependencies are missing / 演示依赖缺失' \
        'uv pip install --python .venv/bin/python -r requirements.txt' >&2
    exit 2
fi
exec "$python_bin" -B -m demo "$@"
