#!/usr/bin/env bash
set -euo pipefail

app_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$app_dir"

runtime_dir="$app_dir/runtime/ubuntu24.04-amd64"
if [[ -d "$runtime_dir/python" && -x /usr/bin/python3.12 && "$(uname -m)" == x86_64 ]]; then
    unset PYTHONHOME
    export PYTHONPATH="$runtime_dir/python"
    export LD_LIBRARY_PATH="$runtime_dir/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    exec /usr/bin/python3.12 -B -S -m hunter130s_sim "$@"
fi

if [[ ! -x .venv/bin/python ]]; then
    printf '%s\n' '便携运行需要 Ubuntu 24.04 amd64 和系统 Python 3.12。其他环境可按 README.md 安装 Python 依赖。' >&2
    exit 1
fi

if [[ -r .venv/lib/libxcb-cursor.so.0 ]]; then
    export LD_LIBRARY_PATH="$app_dir/.venv/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

exec .venv/bin/python -m hunter130s_sim "$@"
