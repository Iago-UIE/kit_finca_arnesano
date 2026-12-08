#!/bin/sh
# Copia de seguridad del gemelo (REQ-0030): InfluxDB (todo el servidor), Node-RED (/data), Grafana
# (grafana.db: lo que se haya cambiado a mano) y el registro del asistente. Con los contenedores en marcha.
#   sh scripts/copia_seguridad.sh            → copias/AAAA-MM-DD_HHMM/
# Restaurar: sh scripts/restaurar.sh copias/AAAA-MM-DD_HHMM
set -eu
cd "$(dirname "$0")/.."
DESTINO="copias/$(date +%Y-%m-%d_%H%M)"
TOKEN="${INFLUX_TOKEN:-lab-finca-token-0001}"
mkdir -p "$DESTINO"
echo "Copia en $DESTINO"

echo "· InfluxDB (influx backup)"
docker exec finca-influxdb rm -rf /tmp/copia
docker exec finca-influxdb influx backup /tmp/copia -t "$TOKEN"
docker cp finca-influxdb:/tmp/copia "$DESTINO/influxdb"
docker exec finca-influxdb rm -rf /tmp/copia

echo "· Node-RED (flujo, credenciales y contexto)"
docker cp finca-nodered:/data "$DESTINO/nodered"
rm -rf "$DESTINO/nodered/datos" "$DESTINO/nodered/node_modules"   # el CSV ya está en el repositorio; los nodos los instala la imagen

echo "· Grafana (grafana.db)"
docker cp finca-grafana:/var/lib/grafana/grafana.db "$DESTINO/grafana.db"

echo "· Registro del asistente"
[ -f registro/asistente.jsonl ] && cp registro/asistente.jsonl "$DESTINO/asistente.jsonl" || echo "  (todavía no hay registro)"

docker compose images > "$DESTINO/versiones.txt" 2>/dev/null || true
echo "Hecho. Tamaño: $(du -sh "$DESTINO" | cut -f1)"
