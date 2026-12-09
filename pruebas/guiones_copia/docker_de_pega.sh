#!/bin/sh
# «docker» de pega para probar los guiones de copia y restauración sin Docker (pruebas/guiones_copia/probar.sh).
# Responde como Docker en el caso que diga FALSO_DOCKER y apunta cada orden en FALSO_LOG.
#   ok                   todo va bien (crea ficheros pequeños donde Docker copiaría los de verdad)
#   apagado              Docker Desktop cerrado: todas las órdenes fallan, como el 8-dic-2026 en el portátil
#   parado               Docker responde, pero finca-grafana no está en marcha
#   falla_grafana        falla la copia de grafana.db (a mitad de la copia de seguridad)
#   falla_restore        falla «influx restore» (primer paso de la restauración)
#   falla_grafana_dentro falla la copia de grafana.db dentro del contenedor, con Grafana ya parada
#   grafana_en_bucle     al restaurar, Grafana arranca y se reinicia en bucle (grafana.db a nombre de root, 9-dic-2026)
modo="${FALSO_DOCKER:-ok}"
echo "docker $*" >> "${FALSO_LOG:-/dev/null}"
if [ "$modo" = apagado ]; then
  echo 'error during connect: Get "http://%2F%2F.%2Fpipe%2FdockerDesktopLinuxEngine/v1.47/version": open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.' >&2
  exit 1
fi
ruta() { printf '%s' "$1" | tr '\\' '/'; }   # PowerShell pasa las rutas con \
case "$1" in
  version) echo "27.3.1"; exit 0 ;;
  inspect)
    for ultimo in "$@"; do :; done
    case "$3" in
      *State*RestartCount*) if [ "$modo" = grafana_en_bucle ]; then echo "false true 2"; else echo "true false 0"; fi ;;
      *RestartCount*) echo 0 ;;
      *) if [ "$modo" = parado ] && [ "$ultimo" = finca-grafana ]; then echo false; else echo true; fi ;;
    esac
    exit 0 ;;
  exec)
    case "$*" in
      *"influx backup"*) echo "INFO: Downloading metadata snapshot" >&2; echo "INFO: Backing up TSM for shard 1" >&2 ;;
      *"influx restore"*)
        if [ "$modo" = falla_restore ]; then echo "Error: failed to restore KV snapshot: 401 Unauthorized" >&2; exit 1; fi
        echo "INFO: Restoring KV snapshot" >&2 ;;
    esac
    exit 0 ;;
  cp)
    origen="$2"; destino="$3"
    case "$origen" in
      finca-influxdb:*) d=$(ruta "$destino"); mkdir -p "$d"; echo metadatos > "$d/20261208T120749Z.bolt.gz"; echo shard > "$d/20261208T120749Z.s1.tar.gz" ;;
      finca-nodered:*) d=$(ruta "$destino"); mkdir -p "$d/node_modules/x" "$d/datos" "$d/context"
                       echo '[]' > "$d/flows.json"; echo x > "$d/node_modules/x/i.js"; echo x > "$d/datos/f.csv"; echo '{}' > "$d/context/global.json" ;;
      finca-grafana:*)
        if [ "$modo" = falla_grafana ]; then echo "Error response from daemon: Could not find the file /var/lib/grafana/grafana.db in container finca-grafana" >&2; exit 1; fi
        echo grafana > "$(ruta "$destino")" ;;
      *)
        o=$(ruta "$origen"); [ -e "${o%/.}" ] || { echo "no existe $o" >&2; exit 1; }
        case "$destino" in
          finca-grafana:*) if [ "$modo" = falla_grafana_dentro ]; then echo "Error response from daemon: no space left on device" >&2; exit 1; fi ;;
        esac ;;
    esac
    printf 'Successfully copied 1kB to %s\n' "$destino" >&2
    exit 0 ;;
  compose)
    case "$2" in
      images) printf 'CONTAINER        REPOSITORY   TAG\nfinca-influxdb   influxdb     2.7\n' ;;
      restart) echo " Container finca-$3  Restarted" >&2 ;;
      stop) echo " Container finca-$3  Stopped" >&2 ;;
      start) echo " Container finca-$3  Started" >&2 ;;
    esac
    exit 0 ;;
esac
echo "docker de pega: orden no prevista: $*" >&2
exit 2
