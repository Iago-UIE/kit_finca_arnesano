#!/bin/sh
# Arranque del Node-RED de la finca.
# La primera vez (volumen sin flujo, o con un flujo vacío) copia el flujo de la finca y el token de
# InfluxDB. Si ya hay un flujo (lo has cambiado y has pulsado Deploy), no lo toca.
DATOS="${FINCA_DATOS:-/data}"
ORIGEN="${FINCA_ORIGEN:-/opt/finca}"
FLUJO="$DATOS/flows.json"

if [ ! -s "$FLUJO" ] || [ "$(tr -d ' \r\n\t' < "$FLUJO")" = "[]" ]; then
    cp "$ORIGEN/flows.json" "$FLUJO"
    cp "$ORIGEN/flows_cred.json" "$DATOS/flows_cred.json"
    echo "[finca] Flujo de la finca cargado en $FLUJO (5 pestañas, token de InfluxDB incluido)"
else
    echo "[finca] Ya hay un flujo en $FLUJO: se deja como está"
fi

# Sigue con el arranque normal de la imagen oficial de Node-RED
exec "${FINCA_NODE_RED:-./entrypoint.sh}" "$@"
