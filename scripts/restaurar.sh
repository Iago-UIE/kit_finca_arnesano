#!/bin/sh
# Restaura una copia hecha con scripts/copia_seguridad.sh (REQ-0030). Sobrescribe los datos actuales.
#   sh scripts/restaurar.sh copias/AAAA-MM-DD_HHMM
# Antes de tocar nada comprueba que la copia está completa y que Docker y los contenedores están en marcha. Si una
# orden falla, para y dice qué se ha restaurado ya: nunca escribe «Hecho» después de un error.
set -eu
cd "$(dirname "$0")/.."
ORIGEN="${1:?Indica la carpeta de la copia, por ejemplo copias/2026-12-08_1307}"
ORIGEN="${ORIGEN%/}"
TOKEN="${INFLUX_TOKEN:-lab-finca-token-0001}"

if [ ! -d "$ORIGEN" ]; then
  # 9-dic-2026: «copias/2026-12-09_XXXX» (sin cambiar la hora) decía «incompleta: falta influxdb». Ahora dice cuáles hay.
  hay=""; n=0
  for d in $(ls -1r copias 2>/dev/null || true); do
    if [ "$n" -lt 5 ] && [ -e "copias/$d/influxdb" ] && [ -e "copias/$d/nodered" ] && [ -e "copias/$d/grafana.db" ]; then
      hay="${hay:+$hay, }copias/$d"; n=$((n + 1))
    fi
  done
  echo "ERROR: no existe la copia $ORIGEN. Escribe la carpeta que dijo la copia al terminar («Para restaurarla: ...»)." >&2
  if [ -n "$hay" ]; then echo "Copias completas que hay, la más reciente primero: $hay." >&2
  else echo "No hay ninguna copia completa en la carpeta copias: haz una con scripts/copia_seguridad.sh." >&2; fi
  echo "No se ha restaurado nada." >&2
  exit 1
fi
for parte in influxdb nodered grafana.db; do
  [ -e "$ORIGEN/$parte" ] || { echo "ERROR: la copia $ORIGEN está incompleta: falta $parte. No se ha restaurado nada." >&2; exit 1; }
done
docker version >/dev/null 2>&1 || {
  echo "ERROR: Docker no responde. Arráncalo (en Windows o macOS, abre Docker Desktop y espera a «Engine running»)," >&2
  echo "ejecuta «docker compose up -d» y vuelve a lanzar este guion. No se ha restaurado nada." >&2
  exit 1
}
for c in finca-influxdb finca-nodered finca-grafana; do
  [ "$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null || true)" = "true" ] || {
    echo "ERROR: el contenedor $c no está en marcha. Ejecuta «docker compose up -d» y vuelve a lanzar este guion." >&2
    echo "No se ha restaurado nada." >&2
    exit 1
  }
done
printf "Se van a sobrescribir los datos de InfluxDB, Node-RED y Grafana con %s. ¿Seguir? (s/N) " "$ORIGEN"
read -r r; [ "$r" = "s" ] || { echo "Cancelado: no se ha tocado nada."; exit 0; }

HECHO=""
GRAFANA_PARADA=no
trap 'if [ -z "$HECHO" ]; then echo "ERROR: ha fallado una orden. No se ha restaurado nada." >&2
else echo "ERROR: ha fallado una orden. Ya restaurado: $HECHO. El resto, no: vuelve a lanzar la restauración cuando esté arreglado." >&2; fi
if [ "$GRAFANA_PARADA" = si ]; then echo "Vuelvo a arrancar Grafana." >&2; docker compose start grafana || true; fi' EXIT

echo "· InfluxDB (influx restore --full)"
docker exec finca-influxdb rm -rf /tmp/restaurar
docker cp "$ORIGEN/influxdb" finca-influxdb:/tmp/restaurar
docker exec finca-influxdb influx restore /tmp/restaurar --full -t "$TOKEN"
docker exec finca-influxdb rm -rf /tmp/restaurar
HECHO="InfluxDB"

echo "· Node-RED"
docker cp "$ORIGEN/nodered/." finca-nodered:/data
# docker cp deja lo copiado a nombre de root, y Node-RED funciona con su propio usuario: sin esto no podría guardar nada.
# Solo /data y lo que trae la copia: /data/datos es la carpeta del CSV, montada de solo lectura, y un chown -R de todo
# /data falla en ella (9-dic-2026).
docker exec -u 0 finca-nodered chown node-red:node-red /data
partes=""
for f in $(ls -A "$ORIGEN/nodered"); do partes="$partes /data/$f"; done
[ -z "$partes" ] || docker exec -u 0 finca-nodered chown -R node-red:node-red $partes
docker compose restart nodered
HECHO="$HECHO, Node-RED"

echo "· Grafana"
docker compose stop grafana
GRAFANA_PARADA=si
docker cp "$ORIGEN/grafana.db" finca-grafana:/var/lib/grafana/grafana.db
# Lo mismo con Grafana: con grafana.db a nombre de root no arranca («attempt to write a readonly database», 9-dic-2026)
docker compose run --rm --no-deps -T --user 0 --entrypoint chown grafana grafana:root /var/lib/grafana/grafana.db
docker compose start grafana
GRAFANA_PARADA=no
# «Hecho» solo si Grafana se queda en marcha: el 9-dic se reiniciaba en bucle y el guion de entonces dijo «Hecho»
ESPERA="${RESTAURAR_ESPERA:-15}"
antes=$(docker inspect -f '{{.RestartCount}}' finca-grafana)
echo "  esperando $ESPERA s a que Grafana se quede en marcha..."
sleep "$ESPERA"
estado=$(docker inspect -f '{{.State.Running}} {{.State.Restarting}} {{.RestartCount}}' finca-grafana)
if [ "$estado" != "true false $antes" ]; then
  echo "ERROR: Grafana no se queda en marcha después de restaurar (en marcha, reiniciándose, reinicios: $estado)." >&2
  echo "Mira por qué: docker compose logs --tail 20 grafana" >&2
  exit 1
fi
HECHO="$HECHO, Grafana"

if [ -f "$ORIGEN/asistente.jsonl" ]; then cp "$ORIGEN/asistente.jsonl" registro/asistente.jsonl; HECHO="$HECHO, registro del asistente"; fi
trap - EXIT
echo "Hecho: restaurado $HECHO desde $ORIGEN. Comprueba Grafana (http://localhost:3000) y Node-RED (http://localhost:1880)."
