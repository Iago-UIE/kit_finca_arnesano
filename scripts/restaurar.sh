#!/bin/sh
# Restaura una copia hecha con scripts/copia_seguridad.sh (REQ-0030). Sobrescribe los datos actuales.
#   sh scripts/restaurar.sh copias/AAAA-MM-DD_HHMM
set -eu
cd "$(dirname "$0")/.."
ORIGEN="${1:?Indica la carpeta de la copia, por ejemplo copias/2026-12-01_1830}"
TOKEN="${INFLUX_TOKEN:-lab-finca-token-0001}"
[ -d "$ORIGEN/influxdb" ] || { echo "No encuentro $ORIGEN/influxdb"; exit 1; }
printf "Se van a sobrescribir los datos de InfluxDB, Node-RED y Grafana con %s. ¿Seguir? (s/N) " "$ORIGEN"
read -r r; [ "$r" = "s" ] || { echo "Cancelado"; exit 0; }

echo "· InfluxDB (influx restore --full)"
docker exec finca-influxdb rm -rf /tmp/restaurar
docker cp "$ORIGEN/influxdb" finca-influxdb:/tmp/restaurar
docker exec finca-influxdb influx restore /tmp/restaurar --full -t "$TOKEN"
docker exec finca-influxdb rm -rf /tmp/restaurar

echo "· Node-RED"
docker cp "$ORIGEN/nodered/." finca-nodered:/data
docker compose restart nodered

echo "· Grafana"
docker compose stop grafana
docker cp "$ORIGEN/grafana.db" finca-grafana:/var/lib/grafana/grafana.db
docker compose start grafana

[ -f "$ORIGEN/asistente.jsonl" ] && cp "$ORIGEN/asistente.jsonl" registro/asistente.jsonl
echo "Hecho. Comprueba Grafana (http://localhost:3000) y Node-RED (http://localhost:1880)."
