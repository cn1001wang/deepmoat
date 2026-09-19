#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

# Keep web-triggered database writes behind the local development boundary.
# Override the deployment .env mode for these local processes only.
export ENVIRONMENT=development
export UV_CACHE_DIR="${UV_CACHE_DIR:-$(pwd)/.cache/uv}"
node -e 'const [major,minor]=process.versions.node.split(".").map(Number); if(major<22 || (major===22 && minor<12)){console.error("DeepMoat 开发环境需要 Node >= 22.12，请先切换 Node 版本");process.exit(1)}'
uv run python -m uvicorn app.main:app --host 127.0.0.1 --port 5005 &
api_pid=$!
trap 'kill "$api_pid" 2>/dev/null || true' EXIT INT TERM
cd fe
pnpm dev --host 127.0.0.1 --strictPort
