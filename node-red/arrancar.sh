#!/bin/sh
# Arranque del Node-RED de la finca.
# Carga el flujo de la finca y el token de InfluxDB cuando el volumen no tiene un flujo de verdad:
#   - no hay flows.json, o está vacío ([]);
#   - o solo tiene pestañas y comentarios, como el flujo de ejemplo «WARNING: please check you have
#     started this container with a volume…» que trae la imagen oficial y Docker copia en cada volumen nuevo.
# Si ya hay un flujo con nodos (lo has cambiado y has pulsado Deploy), no lo toca.
DATOS="${FINCA_DATOS:-/data}"
ORIGEN="${FINCA_ORIGEN:-/opt/finca}"
FLUJO="$DATOS/flows.json"

sin_flujo_propio() {
    [ -s "$FLUJO" ] || return 0
    node -e '
        const fs = require("fs");
        let f;
        try { f = JSON.parse(fs.readFileSync(process.argv[1], "utf8")); } catch (e) { process.exit(1); }
        const nodos = Array.isArray(f) ? f : (f && Array.isArray(f.flows) ? f.flows : null);
        if (!nodos) process.exit(1);
        process.exit(nodos.every(n => n && (n.type === "tab" || n.type === "comment")) ? 0 : 1);
    ' "$FLUJO"
}

if sin_flujo_propio; then
    cp "$ORIGEN/flows.json" "$FLUJO"
    cp "$ORIGEN/flows_cred.json" "$DATOS/flows_cred.json"
    echo "[finca] Flujo de la finca cargado en $FLUJO (5 pestañas, token de InfluxDB incluido)"
else
    echo "[finca] Ya hay un flujo con nodos en $FLUJO: se deja como está"
fi

# Sigue con el arranque normal de la imagen oficial de Node-RED
if [ -n "$FINCA_NODE_RED" ]; then exec "$FINCA_NODE_RED" "$@"; fi
cd /usr/src/node-red && exec ./entrypoint.sh "$@"
