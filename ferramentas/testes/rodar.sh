#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

echo "=== 1. Sintaxe Python ==="
while IFS= read -r -d '' pyf; do
  python3 -m py_compile "$pyf"
done < <(find ferramentas abstracao/scripts -name "*.py" -print0)
echo "PASS  sintaxe Python"

echo "=== 2. Integridade da Camada de Abstração ==="
python3 ferramentas/sync_assets.py --check
python3 ferramentas/validate.py
python3 ferramentas/build.py
python3 ferramentas/sync_md.py --check
echo "PASS  todos os testes do pokemonfireredmaker passaram!"
