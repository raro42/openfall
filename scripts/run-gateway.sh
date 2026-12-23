#!/bin/zsh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT/gateway"
if [ ! -f config.json ]; then
  cp config.example.json config.json
fi
export OPENFALL_CONFIG="$ROOT/gateway/config.json"
exec python3 openfall_gateway.py
