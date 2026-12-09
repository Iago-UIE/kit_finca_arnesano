#!/bin/sh
# Prueba los guiones de copia y restauración (scripts/copia_seguridad.* y scripts/restaurar.*) sin Docker, contra un
# «docker» de pega que simula cada caso: Docker apagado, un contenedor parado, un fallo a mitad, una copia
# incompleta, una copia que no existe (9-dic), un fallo al restaurar InfluxDB, un fallo con Grafana parada,
# Grafana que no arranca después de restaurar (9-dic), cancelar y los casos buenos.
# Se añadió el 8-dic-2026, después de que la copia dijera «Hecho.» sin haber copiado nada (docs/08_verificacion.md,
# §8.4.8). Las versiones .ps1 se prueban si hay PowerShell 7 (pwsh); Windows PowerShell 5.1 no se prueba aquí.
#   sh pruebas/guiones_copia/probar.sh              un ✔ o ✘ por caso; termina con error si alguno falla
#   sh pruebas/guiones_copia/probar.sh --detalle    además, lo que escribe cada guion
set -u
AQUI="$(cd "$(dirname "$0")" && pwd)"
KIT="$(cd "$AQUI/../.." && pwd)"
DETALLE=no; [ "${1:-}" = "--detalle" ] && DETALLE=si
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/bin" "$TMP/kit/registro"
cp "$AQUI/docker_de_pega.sh" "$TMP/bin/docker"; chmod +x "$TMP/bin/docker"
cp -R "$KIT/scripts" "$TMP/kit/scripts"
echo '{"pregunta":"prueba"}' > "$TMP/kit/registro/asistente.jsonl"
PATH="$TMP/bin:$PATH"; export PATH
RESTAURAR_ESPERA=0; export RESTAURAR_ESPERA      # sin esperar a Grafana: el docker de pega contesta enseguida
casos=0; fallos=0

bien() { casos=$((casos + 1)); echo "  ✔ $1"; }
mal() { casos=$((casos + 1)); fallos=$((fallos + 1)); echo "  ✘ $1"; sed 's/^/      | /' "$TMP/salida"; }
detalle() { [ "$DETALLE" = si ] && sed 's/^/      | /' "$TMP/salida"; return 0; }

# lanzar <sh|pwsh> <guion> <modo de docker> [respuesta] [argumento]: deja la salida en $TMP/salida y el código en $cod
lanzar() {
  : > "$TMP/log"
  if [ "$1" = sh ]; then
    (cd "$TMP/kit" && printf '%s\n' "${4:-}" | FALSO_DOCKER="$3" FALSO_LOG="$TMP/log" sh "scripts/$2.sh" ${5:+"$5"}) > "$TMP/salida" 2>&1
  else
    (cd "$TMP/kit" && printf '%s\n' "${4:-}" | FALSO_DOCKER="$3" FALSO_LOG="$TMP/log" pwsh -NoProfile -File "scripts/$2.ps1" ${5:+"$5"}) > "$TMP/salida" 2>&1
  fi
  cod=$?
}
dice() { grep -q "$1" "$TMP/salida"; }
copias() { ls "$TMP/kit/copias" 2>/dev/null | grep -v '^incompleta$' | wc -l | tr -d ' '; }

probar() {  # probar <sh|pwsh>
  int="$1"
  echo "copia_seguridad ($int)"
  for modo in apagado parado falla_grafana; do
    rm -rf "$TMP/kit/copias"; lanzar "$int" copia_seguridad "$modo"
    if [ "$cod" = 1 ] && [ "$(copias)" = 0 ] && dice ERROR && ! dice Hecho; then bien "$modo: para, lo dice y no deja copia"; detalle; else mal "$modo (código $cod, $(copias) copias)"; fi
  done
  rm -rf "$TMP/kit/copias"; lanzar "$int" copia_seguridad ok
  d="$TMP/kit/copias/$(ls "$TMP/kit/copias" 2>/dev/null | head -1)"
  if [ "$cod" = 0 ] && [ "$(copias)" = 1 ] && [ -s "$d/grafana.db" ] && [ -s "$d/asistente.jsonl" ] && [ -n "$(ls "$d/influxdb" 2>/dev/null)" ] \
     && [ -s "$d/nodered/flows.json" ] && [ ! -e "$d/nodered/node_modules" ] && [ ! -e "$d/nodered/datos" ] && dice "Hecho: copia completa"; then
    bien "ok: copia completa, sin node_modules ni datos"; detalle
  else mal "ok (código $cod)"; fi
  buena="copias/$(ls "$TMP/kit/copias" | head -1)"
  mkdir -p "$TMP/kit/copias/incompleta/influxdb"

  echo "restaurar ($int)"
  lanzar "$int" restaurar ok s copias/2026-12-09_XXXX
  if [ "$cod" = 1 ] && dice "no existe la copia" && dice "$buena" && ! dice "copias.incompleta" && dice "No se ha restaurado nada" && [ ! -s "$TMP/log" ]; then
    bien "copia que no existe: dice cuáles hay y no toca Docker"; detalle; else mal "copia que no existe (código $cod)"; fi
  lanzar "$int" restaurar ok s copias/incompleta
  if [ "$cod" = 1 ] && dice "falta nodered" && dice "No se ha restaurado nada" && [ ! -s "$TMP/log" ]; then bien "copia incompleta: no toca Docker"; detalle; else mal "copia incompleta (código $cod)"; fi
  lanzar "$int" restaurar apagado s "$buena"
  if [ "$cod" = 1 ] && dice "Docker no responde" && dice "No se ha restaurado nada"; then bien "Docker apagado: lo dice"; detalle; else mal "Docker apagado (código $cod)"; fi
  lanzar "$int" restaurar ok n "$buena"
  if [ "$cod" = 0 ] && dice "Cancelado" && ! grep -q "docker exec\|docker cp" "$TMP/log"; then bien "cancelar: no toca nada"; detalle; else mal "cancelar (código $cod)"; fi
  lanzar "$int" restaurar falla_restore s "$buena"
  if [ "$cod" = 1 ] && dice "No se ha restaurado nada" && ! dice "Hecho"; then bien "falla InfluxDB: para y no restaura lo demás"; detalle; else mal "falla InfluxDB (código $cod)"; fi
  lanzar "$int" restaurar falla_grafana_dentro s "$buena"
  if [ "$cod" = 1 ] && dice "Ya restaurado: InfluxDB, Node-RED" && [ "$(tail -1 "$TMP/log")" = "docker compose start grafana" ]; then bien "falla con Grafana parada: dice qué falta y la vuelve a arrancar"; detalle; else mal "falla con Grafana parada (código $cod)"; fi
  lanzar "$int" restaurar grafana_en_bucle s "$buena"
  if [ "$cod" = 1 ] && dice "Grafana no se queda en marcha" && dice "docker compose logs" && ! dice "Hecho"; then bien "Grafana no arranca tras restaurar: lo dice y no escribe «Hecho»"; detalle; else mal "Grafana en bucle (código $cod)"; fi
  echo '{"pregunta":"otra"}' >> "$TMP/kit/registro/asistente.jsonl"
  lanzar "$int" restaurar ok s "$buena"
  if [ "$cod" = 0 ] && dice "Hecho: restaurado InfluxDB, Node-RED, Grafana, registro del asistente" && cmp -s "$TMP/kit/registro/asistente.jsonl" "$TMP/kit/$buena/asistente.jsonl" \
     && grep -q "docker exec -u 0 finca-nodered chown node-red:node-red /data$" "$TMP/log" \
     && grep -q "docker exec -u 0 finca-nodered chown -R node-red:node-red .*/data/flows.json" "$TMP/log" \
     && ! grep -q "chown -R node-red:node-red /data$" "$TMP/log" && ! grep -q "/data/datos" "$TMP/log" \
     && grep -q "docker compose run --rm --no-deps -T --user 0 --entrypoint chown grafana grafana:root /var/lib/grafana/grafana.db" "$TMP/log" \
     && [ "$(grep -n "entrypoint chown grafana" "$TMP/log" | cut -d: -f1)" -lt "$(grep -n "compose start grafana" "$TMP/log" | cut -d: -f1)" ]; then
    bien "ok: restaura las cuatro partes y devuelve los ficheros a Node-RED y a Grafana"; detalle; else mal "ok (código $cod)"; fi
  rm -rf "$TMP/kit/copias"
}

probar sh
if command -v pwsh > /dev/null 2>&1; then probar pwsh
else echo "(sin pwsh: las versiones .ps1 no se prueban aquí)"; fi
echo "$casos casos, $fallos fallan."
[ "$fallos" = 0 ]
