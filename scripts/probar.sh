#!/bin/sh
# Todas las pruebas automáticas que no necesitan Docker, con una orden (REQ-31).
#   sh scripts/probar.sh            pruebas básicas: Python, flujo de Node-RED, arranque y trazabilidad
#   sh scripts/probar.sh --todo     además la maqueta 3D y las consultas de Grafana (hace npm install)
# Requisitos: Python 3.11+ con pruebas/requirements.txt, Node 18+ y sh.
set -u
cd "$(dirname "$0")/.."
fallos=0
paso() { echo; echo "== $1"; shift; if "$@"; then echo "-> bien"; else echo "-> FALLA"; fallos=$((fallos + 1)); fi; }
PY=$(command -v python3 || command -v python)

paso "Modelos, KPI, escenarios y registro (PRU-06, 10, 11, 13, 20)" "$PY" -m pytest pruebas -q -p no:cacheprovider
paso "Funciones del flujo de Node-RED (PRU-02 a 05)" node --test pruebas/flujo.test.js
paso "Arranque de Node-RED (PRU-14)" sh pruebas/arranque_nodered.sh
paso "Trazabilidad completa (PRU-20)" "$PY" docs/herramientas/trazabilidad.py --comprobar
if [ "${1:-}" = "--todo" ]; then
    paso "Consultas Flux de Grafana (PRU-17)" sh -c "cd grafana/pruebas && npm install --no-audit --no-fund --silent && node validar_flux.js"
    paso "Grabación de agosto con el código del kit (PRU-01)" node visor/herramientas/grabar.js
    paso "Maqueta 3D (PRU-16)" sh -c "cd visor/pruebas && npm install --no-audit --no-fund --silent && npx playwright install chromium && node probar_visor.js --directo"
fi
echo
if [ "$fallos" -eq 0 ]; then echo "Todas las pruebas pasan."; else echo "$fallos bloques de pruebas fallan."; fi
exit "$fallos"
