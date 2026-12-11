#!/usr/bin/env bash
# 用当前虚拟环境或可用解释器运行同一份跨平台自检。
set -eu
SKILL_ROOT="$(cd "$(dirname "$0")" && pwd)"
if [ -n "${PY:-}" ]; then
  exec "$PY" -X utf8 "$SKILL_ROOT/scripts/setup_env.py" "$@"
fi
if [ -n "${VIRTUAL_ENV:-}" ]; then
  exec python -X utf8 "$SKILL_ROOT/scripts/setup_env.py" "$@"
fi
for candidate in "$HOME/.workbuddy/binaries/python/envs/default/Scripts/python.exe" \
                 "$HOME/.workbuddy/binaries/python/envs/default/bin/python" python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    exec "$candidate" -X utf8 "$SKILL_ROOT/scripts/setup_env.py" "$@"
  fi
done
echo "找不到 Python 3.9+，请先激活虚拟环境或通过 PY 指定解释器。" >&2
exit 1
