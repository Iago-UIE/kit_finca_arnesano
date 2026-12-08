#!/bin/sh
# Todas las pruebas automáticas que no necesitan Docker, con una orden (REQ-0031).
#   sh scripts/probar.sh            pruebas básicas: Python, flujo de Node-RED, arranque y trazabilidad
#   sh scripts/probar.sh --todo     además la maqueta 3D, su exportación glTF y las consultas de Grafana (hace npm install)
# La cadena en marcha (Docker) se comprueba aparte: docker compose exec gemelo python verificar.py
# Requisitos: Python 3.11+ con pruebas/requirements.txt, Node 18+ y sh.
set -u
cd "$(dirname "$0")/.."
fallos=0
paso() { echo; echo "== $1"; shift; if "$@"; then echo "-> bien"; else echo "-> FALLA"; fallos=$((fallos + 1)); fi; }
PY=$(command -v python3 || command -v python)

paso "Modelos, KPI, escenarios, registro, duplicados, LLM, tabla de decisión, umbral, finca simulada y avisos por correo (PRU-06, 09, 10, 11, 13, 20, 23, 24, 26, 29, 31, 32, 33, 36, 37)" "$PY" -m pytest pruebas -q -p no:cacheprovider
paso "Funciones del flujo de Node-RED (PRU-02 a 05, 32 y 35)" node --test pruebas/flujo.test.js
paso "Arranque de Node-RED (PRU-14)" sh pruebas/arranque_nodered.sh
paso "Trazabilidad completa (PRU-20)" "$PY" docs/herramientas/trazabilidad.py --comprobar
if [ "${1:-}" = "--todo" ]; then
    paso "Consultas Flux de Grafana (PRU-17)" sh -c "cd grafana/pruebas && npm install --no-audit --no-fund --silent && node validar_flux.js"
    paso "Grabación de agosto con el código del kit (PRU-01)" node visor/herramientas/grabar.js
    paso "Tabla de decisión emulada sobre agosto entero (PRU-30)" "$PY" grafana/pruebas/emular_tabla.py
    paso "Finca simulada por el flujo y el servicio del kit (PRU-33)" sh -c "node visor/herramientas/grabar.js --simulacion && \"$PY\" python/evaluar_simulacion.py --comprobar"
    paso "Maqueta 3D (PRU-16 y 35)" sh -c "cd visor/pruebas && npm install --no-audit --no-fund --silent && npx playwright install chromium && node probar_visor.js --directo"
    paso "Maqueta en glTF, válida y con sus tags (PRU-21)" sh -c "cd visor/pruebas && node exportar_maqueta.js"
fi
echo
if [ "$fallos" -eq 0 ]; then echo "Todas las pruebas pasan."; else echo "$fallos bloques de pruebas fallan."; fi
exit "$fallos"
