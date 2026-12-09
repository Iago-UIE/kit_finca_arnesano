#!/bin/sh
# Copia de seguridad del gemelo (REQ-0030): InfluxDB (todo el servidor), Node-RED (/data), Grafana
# (grafana.db: lo que se haya cambiado a mano) y el registro del asistente. Con los contenedores en marcha.
#   sh scripts/copia_seguridad.sh            → copias/AAAA-MM-DD_HHMM/
# Restaurar: sh scripts/restaurar.sh copias/AAAA-MM-DD_HHMM
# Antes de copiar nada comprueba que Docker y los contenedores están en marcha. Si una orden falla, para y borra la
# copia a medias: solo escribe «Hecho» cuando se ha copiado todo.
set -eu
cd "$(dirname "$0")/.."
TOKEN="${INFLUX_TOKEN:-lab-finca-token-0001}"

docker version >/dev/null 2>&1 || {
  echo "ERROR: Docker no responde. Arráncalo (en Windows o macOS, abre Docker Desktop y espera a «Engine running»)," >&2
  echo "ejecuta «docker compose up -d» y vuelve a lanzar este guion. No se ha hecho ninguna copia." >&2
  exit 1
}
for c in finca-influxdb finca-nodered finca-grafana; do
  [ "$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null || true)" = "true" ] || {
    echo "ERROR: el contenedor $c no está en marcha. Ejecuta «docker compose up -d» y vuelve a lanzar este guion." >&2
    echo "No se ha hecho ninguna copia." >&2
    exit 1
  }
done

DESTINO="copias/$(date +%Y-%m-%d_%H%M)"
[ -e "$DESTINO" ] && DESTINO="copias/$(date +%Y-%m-%d_%H%M%S)"
mkdir -p "$DESTINO"
trap 'echo "ERROR: ha fallado una orden. La copia se había quedado a medias y se ha borrado ($DESTINO): no hay copia nueva." >&2; rm -rf "$DESTINO"' EXIT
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
if [ -f registro/asistente.jsonl ]; then cp registro/asistente.jsonl "$DESTINO/asistente.jsonl"; echo "  copiado"
else echo "  (todavía no hay registro)"; fi

docker compose images > "$DESTINO/versiones.txt" 2>/dev/null || echo "  (no se han podido apuntar las versiones de las imágenes)"

# Lo copiado tiene que estar y no estar vacío
[ -n "$(ls -A "$DESTINO/influxdb" 2>/dev/null)" ] && [ -n "$(ls -A "$DESTINO/nodered" 2>/dev/null)" ] && [ -s "$DESTINO/grafana.db" ] || {
  echo "ERROR: falta una parte de la copia, o está vacía." >&2
  exit 1
}
trap - EXIT
echo "Hecho: copia completa en $DESTINO ($(du -sh "$DESTINO" | cut -f1))"
echo "Para restaurarla: sh scripts/restaurar.sh $DESTINO"
