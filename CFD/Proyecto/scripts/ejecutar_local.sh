#!/usr/bin/env bash
# Sin argumentos muestra el plan; sólo --ejecutar autoriza el lanzamiento explícito.
set -eo pipefail
script_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ $# == 0 ]]; then
    exec python3 "$script_root/ejecutar.py" B --stage piloto
fi
if [[ $# == 1 && $1 == --ejecutar ]]; then
    source /opt/openfoam14/etc/bashrc
    exec python3 "$script_root/ejecutar_B.py" --ejecutar
fi
echo 'Uso: ejecutar_local.sh [--ejecutar]. La malla debe superar primero el criterio documentado.' >&2
exit 2
