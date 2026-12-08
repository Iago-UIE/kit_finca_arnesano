#!/usr/bin/env python3
"""Lee visor/maqueta/finca_arnesano.glb y escribe su jerarquía (finca → sector → equipo) con los datos que lleva
cada elemento: identificador, tags MQTT y configuración. No necesita nada instalado.

    python visor/herramientas/estructura_maqueta.py            imprime la tabla en Markdown
    python visor/herramientas/estructura_maqueta.py --json     imprime el árbol en JSON
"""
import json
import struct
import sys
from pathlib import Path

GLB = Path(__file__).resolve().parents[1] / "maqueta" / "finca_arnesano.glb"


def leer(ruta=GLB):
    b = Path(ruta).read_bytes()
    magia, version, total = struct.unpack_from("<4sII", b, 0)
    assert magia == b"glTF" and version == 2, "no es un fichero glTF 2.0 binario"
    largo, tipo = struct.unpack_from("<I4s", b, 12)
    assert tipo == b"JSON"
    return json.loads(b[20:20 + largo].decode("utf-8"))


def arbol(g):
    nodos = g["nodes"]

    def bajar(i, nivel):
        n = nodos[i]
        hijos = [h for k in n.get("children", []) for h in bajar(k, nivel + (1 if n.get("name") else 0))]
        if not n.get("name"):                      # los agrupadores sin nombre no cuentan como nivel
            return hijos
        return [{"nombre": n["name"], "nivel": nivel, "datos": n.get("extras", {}), "hijos": hijos}]
    raices = g["scenes"][g.get("scene", 0)]["nodes"]
    return [x for r in raices for x in bajar(r, 0)]


def filas(a, salida):
    for n in a:
        d = n["datos"]
        tags = d.get("tags_mqtt") or d.get("tag_mqtt") or ""
        if isinstance(tags, dict):
            tags = ", ".join(f"`{v}`" if v else f"{k}: no tiene" for k, v in tags.items())
        elif tags:
            tags = f"`{tags}`"
        otros = "; ".join(f"{k}: {v}" for k, v in d.items() if k not in ("tags_mqtt", "tag_mqtt") and not isinstance(v, (dict, list)))
        salida.append(f"| {'· ' * n['nivel']}`{n['nombre']}` | {tags or '—'} | {otros or '—'} |")
        filas(n["hijos"], salida)


def main():
    g = leer()
    a = arbol(g)
    if "--json" in sys.argv:
        print(json.dumps(a, ensure_ascii=False, indent=1))
        return
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    out = ["| Elemento (jerarquía) | Tags MQTT | Otros datos del elemento |", "|---|---|---|"]
    filas(a, out)
    print("\n".join(out))
    print(f"\n{len(g['nodes'])} nodos · {len(g.get('meshes', []))} mallas · {len(g.get('materials', []))} materiales · "
          f"escrito por {g['asset'].get('generator')} · glTF {g['asset']['version']}")


if __name__ == "__main__":
    main()
