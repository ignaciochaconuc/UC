#!/usr/bin/env bash
# Cuerpo neutral para una asignación ya concedida. NO envía trabajos.
# El entorno Foundation14 y MPI se carga externamente según el clúster real.
set -euo pipefail
task_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
exec python3 "$task_root/tools/run_case.py" "$@"
