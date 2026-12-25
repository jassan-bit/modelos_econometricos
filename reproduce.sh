#!/usr/bin/env bash
# Linux. Desde un clon con CPython 3.11–3.13 y g++ disponibles:
# python -m venv /tmp/venv_paper5
# source /tmp/venv_paper5/bin/activate
# python -m pip install -r requirements.txt -c environment-lock.txt
# P5_OUT="$HOME/paper5-replica" bash reproduce.sh
set -euo pipefail
src=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
python_bin=$(command -v "${P5_PYTHON:-python}")
command -v g++ >/dev/null || { echo "Se requiere g++ con C++17." >&2; exit 1; }
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export PYTHONHASHSEED=42 PYTHONUNBUFFERED=1 MPLBACKEND=Agg
export P5_PROCESSES="${P5_PROCESSES:-2}"
unset PYTHONOPTIMIZE PYTHONPATH
steps=(download prepare vol tails infer engine freeze forecast evaluate verify)
for step in "${steps[@]}" figures; do
    [[ -f "$src/$step.py" ]] || { echo "Falta $step.py en el clon" >&2; exit 1; }
done
if [[ -n "${P5_OUT:-}" ]]; then
    mkdir -p -- "$P5_OUT"
    out=$(cd -- "$P5_OUT" && pwd -P)
else
    out=$(mktemp -d "${TMPDIR:-/tmp}/paper5.XXXXXXXX")
fi
if [[ -n "$(ls -A -- "$out")" ]]; then
    echo "P5_OUT debe ser un directorio nuevo o vacío. Se conserva $out" >&2
    exit 1
fi
echo "Directorio de la réplica: $out"
mkdir -p "$out"/{config,audit}
cp "$src"/*.py "$src/vol.cpp" "$src/requirements.txt" "$src/environment-lock.txt" "$out/"
cp "$src/config/design.json" "$out/config/"
# Solo se heredan los manifiestos que detectan revisiones de Binance.
for manifest in "$src"/audit/sources_{5m,4h}.csv; do
    if [[ -f "$manifest" ]]; then cp "$manifest" "$out/audit/"; fi
done
if command -v git >/dev/null && git -C "$src" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$src" rev-parse HEAD > "$out/audit/source_commit.txt"
fi
if [[ -n "${P5_CACHE:-}" ]]; then
    export P5_CACHE=$("$python_bin" -c 'import os, pathlib; print(pathlib.Path(os.environ["P5_CACHE"]).resolve())')
fi
cd -- "$out"
g++ --version | head -n 1 > audit/compiler.txt
"$python_bin" - <<'PY'
from importlib.metadata import version
from pathlib import Path
import json, platform, sys
import numpy, pandas, scipy, pyarrow, matplotlib, PIL
if not __debug__:
    raise SystemExit("Las aserciones son obligatorias")
packages = [line.split("==")[0] for line in Path("environment-lock.txt").read_text().splitlines() if "==" in line]
info = dict(python=sys.version, platform=platform.platform(), packages={p:version(p) for p in packages})
Path("audit/replica_environment.json").write_text(json.dumps(info,indent=2)+"\n")
print(info)
PY
for step in "${steps[@]}"; do
    printf '\n>>> %s.py\n' "$step"
    "$python_bin" "$step.py"
done
printf '\nRéplica concluida y verificada en %s\n' "$out"
