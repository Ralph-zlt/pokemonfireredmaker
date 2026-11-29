#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

case "${1:-}" in
  --check)
    python3 ferramentas/validate.py
    python3 ferramentas/build.py
    python3 ferramentas/sync_assets.py --check
    python3 ferramentas/sync_md.py --check
    echo "✅ --check aprovado!"
    ;;
  --clean)
    make -C projeto-c clean
    ;;
  "")
    python3 ferramentas/validate.py
    python3 ferramentas/build.py
    make -C projeto-c -j"$(nproc)"
    cp projeto-c/pokefirered.gba pokefirered.gba
    echo "✅ ROM compilada: $ROOT/pokefirered.gba"
    sha1sum pokefirered.gba
    ;;
  *)
    echo "Uso: ./compilar.sh [--check | --clean]"
    exit 1
    ;;
esac
