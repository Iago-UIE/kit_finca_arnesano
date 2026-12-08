#!/bin/sh
# PRU-14 · Arranque de Node-RED: node-red/arrancar.sh carga el flujo de la finca en un volumen nuevo
# (o con el flujo de aviso que trae la imagen oficial), actualiza el flujo de una versión anterior del kit
# si nadie lo ha tocado y no toca un flujo propio. Necesita sh y node.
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
cp "$KIT/node-red/huella_flujo.js" "$ORIGEN/huella_flujo.js"
# Un «flujo de una versión anterior» de prueba, con su huella apuntada como las de verdad
VIEJO="$TMP/viejo.json"
printf "%s" "[{\"id\":\"t1\",\"type\":\"tab\",\"label\":\"kit viejo\"},{\"id\":\"f1\",\"type\":\"function\",\"z\":\"t1\",\"name\":\"Publicar como sensores\",\"func\":\"return msg;\"}]" > "$VIEJO"
printf '[{"version": "de prueba", "sha256": "%s"}]' "$(node "$KIT/node-red/huella_flujo.js" "$VIEJO")" > "$ORIGEN/flujos_anteriores.json"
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

caso "flujo de una versión anterior del kit, sin tocar: lo actualiza, guarda copia y conserva el token" \
     'cp "$VIEJO" "$DATOS/flows.json"; printf "%s" "{\"token\":\"el-que-ya-habia\"}" > "$DATOS/flows_cred.json"' \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json" && cmp -s "$DATOS/flows_anterior.json" "$VIEJO" && grep -q "el-que-ya-habia" "$DATOS/flows_cred.json" && grep -q "actualizado" "$TMP/log_$1"'

caso "el mismo flujo anterior con otro sangrado y otro orden: también lo reconoce" \
     'node -e "const f=JSON.parse(require(\"fs\").readFileSync(process.argv[1],\"utf8\")).reverse(); require(\"fs\").writeFileSync(process.argv[2], JSON.stringify(f, null, 4))" "$VIEJO" "$DATOS/flows.json"' \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json"'

caso "flujo anterior del kit con un cambio de quien lo usa: no lo toca" \
     'sed "s/return msg;/return null;/" "$VIEJO" > "$DATOS/flows.json"; cp "$DATOS/flows.json" "$TMP/cambiado.json"' \
     'cmp -s "$DATOS/flows.json" "$TMP/cambiado.json" && [ ! -e "$DATOS/flows_anterior.json" ] && grep -q "se deja como está" "$TMP/log_$1"'

caso "el flujo de esta versión ya cargado: no hace nada" \
     'cp "$ORIGEN/flows.json" "$DATOS/flows.json"' \
     'cmp -s "$DATOS/flows.json" "$ORIGEN/flows.json" && [ ! -e "$DATOS/flows_anterior.json" ] && grep -q "se deja como está" "$TMP/log_$1"'

# Las huellas del flujo de las versiones 6 y 6.1 (desplegadas el 3 y el 4-dic) y de la 7 (4-dic; la que tenía cargada
# el autor el 6-dic) están en la lista del kit, y el flujo de esta versión no lo está
if grep -q "d4d0cfbdc64a948f8061fedefbc9773a1fd3c8cc0e624c6cf0785fae8654cb94" "$KIT/node-red/flujos_anteriores.json" \
   && grep -q "d26fab9c1dd8a7a09aaf05f354f25968c2bbaa6438d7126540974a074ae5d70c" "$KIT/node-red/flujos_anteriores.json" \
   && ! node "$KIT/node-red/huella_flujo.js" "$KIT/node-red/flujo_finca_arnesano.json" "$KIT/node-red/flujos_anteriores.json" > /dev/null; then
    echo "ok   · la lista del kit reconoce el flujo de las versiones 6, 6.1 y 7, y no confunde con ellas el flujo actual"
else
    echo "FALLA · lista de flujos anteriores del kit"; fallos=$((fallos + 1))
fi

if [ "$fallos" -eq 0 ]; then echo "PRU-14: 10 de 10 casos correctos"; else echo "PRU-14: $fallos casos fallan"; fi
exit "$fallos"
