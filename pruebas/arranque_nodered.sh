#!/bin/sh
# PRU-14 · Arranque de Node-RED: node-red/arrancar.sh carga el flujo de la finca en un volumen nuevo
# (o con el flujo de aviso que trae la imagen oficial) y no toca un flujo propio. Necesita sh y node.
# Ejecutar: sh pruebas/arranque_nodered.sh
set -u
AQUI=$(cd "$(dirname "$0")" && pwd)
KIT=$(dirname "$AQUI")
SCRIPT="$KIT/node-red/arrancar.sh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
ORIGEN="$TMP/origen"; mkdir -p "$ORIGEN"
cp "$KIT/node-red/flujo_finca_arnesano.json" "$ORIGEN/flows.json"
cp "$KIT/node-red/flows_cred.json" "$ORIGEN/flows_cred.json"
fallos=0

caso() {   # caso <nombre> <preparación> <comprobación>
    DATOS="$TMP/datos_$1"; rm -rf "$DATOS"; mkdir -p "$DATOS"
    eval "$2"
    FINCA_DATOS="$DATOS" FINCA_ORIGEN="$ORIGEN" FINCA_NODE_RED=true sh "$SCRIPT" > "$TMP/log_$1" 2>&1
    if eval "$3"; then echo "ok   · $1"; else echo "FALLA · $1"; cat "$TMP/log_$1"; fallos=$((fallos + 1)); fi
}

caso "volumen vacío: carga el flujo y el token" \
     ":" \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json" && cmp -s "$DATOS/flows_cred.json" "$ORIGEN/flows_cred.json"'

caso "flujo de aviso de la imagen oficial (solo pestaña y comentario): lo sustituye" \
     'printf "%s" "[{\"id\":\"t1\",\"type\":\"tab\"},{\"id\":\"c1\",\"type\":\"comment\",\"z\":\"t1\",\"name\":\"WARNING: please check you have started this container with a volume\"}]" > "$DATOS/flows.json"' \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json"'

caso "flujo propio con nodos: no lo toca" \
     'printf "%s" "[{\"id\":\"t1\",\"type\":\"tab\"},{\"id\":\"i1\",\"type\":\"inject\",\"z\":\"t1\"}]" > "$DATOS/flows.json"; cp "$DATOS/flows.json" "$TMP/propio.json"' \
     'cmp -s "$DATOS/flows.json" "$TMP/propio.json" && grep -q "se deja como está" "$TMP/log_$1"'

caso "flujo ilegible: no lo toca (mejor no pisar algo que no se entiende)" \
     'printf "%s" "esto no es JSON" > "$DATOS/flows.json"' \
     'grep -q "esto no es JSON" "$DATOS/flows.json"'

caso "fichero vacío: carga el flujo" \
     ': > "$DATOS/flows.json"' \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json"'

if [ "$fallos" -eq 0 ]; then echo "PRU-14: 5 de 5 casos correctos"; else echo "PRU-14: $fallos casos fallan"; fi
exit "$fallos"
