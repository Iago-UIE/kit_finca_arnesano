#!/usr/bin/env python3
"""Trazabilidad del gemelo: capacidades → requisitos → componentes → pruebas, en los dos sentidos.

Lee docs/trazabilidad/trazabilidad.yaml (la única fuente) y escribe las tablas generadas entre las marcas
<!-- inicio:NOMBRE --> y <!-- fin:NOMBRE --> de docs/02_requisitos.md y docs/08_verificacion.md.

    python docs/herramientas/trazabilidad.py              regenera las tablas y las fichas
    python docs/herramientas/trazabilidad.py --comprobar  solo comprueba; sale con error si hay huecos
"""
import re
import sys
from collections import Counter
from pathlib import Path

import yaml

DOCS = Path(__file__).resolve().parents[1]
FUENTE = DOCS / "trazabilidad" / "trazabilidad.yaml"
PRIORIDADES = ("Imprescindible", "Deseable")
METODOS = ("Prueba", "Análisis", "Demostración", "Inspección")
ESTADOS = ("Cumple", "Parcial", "Pendiente", "No cumple")
CAMPOS = ("id", "nombre", "tipo", "prioridad", "texto", "criterio", "verificacion",
          "capacidades", "componentes", "pruebas", "estado", "evidencia")


def cargar():
    return yaml.safe_load(FUENTE.read_text(encoding="utf-8"))


def comprobar(t):
    """Devuelve la lista de problemas de trazabilidad (vacía si todo está bien)."""
    mal = []
    caps, comps, prus, reqs = t["capacidades"], t["componentes"], t["pruebas"], t["requisitos"]
    ids = [r.get("id") for r in reqs]
    for i, n in Counter(ids).items():
        if n > 1:
            mal.append(f"{i} está repetido")
    if not 20 <= len(reqs) <= 40:
        mal.append(f"hay {len(reqs)} requisitos; la rúbrica pide entre 20 y 40")
    for r in reqs:
        rid = r.get("id", "?")
        for c in CAMPOS:
            if r.get(c) in (None, "", []):
                mal.append(f"{rid}: falta «{c}»")
        if r.get("prioridad") not in PRIORIDADES:
            mal.append(f"{rid}: prioridad «{r.get('prioridad')}» no es {' ni '.join(PRIORIDADES)}")
        if r.get("verificacion") not in METODOS:
            mal.append(f"{rid}: método «{r.get('verificacion')}» no es uno de {', '.join(METODOS)}")
        if r.get("estado") not in ESTADOS:
            mal.append(f"{rid}: estado «{r.get('estado')}» no es uno de {', '.join(ESTADOS)}")
        for campo, tabla in (("capacidades", caps), ("componentes", comps), ("pruebas", prus)):
            for x in r.get(campo) or []:
                if x not in tabla:
                    mal.append(f"{rid}: {x} no existe en «{campo}»")
    usados = lambda campo: {x for r in reqs for x in (r.get(campo) or [])}
    for campo, tabla, que in (("capacidades", caps, "capacidad"), ("componentes", comps, "componente"),
                              ("pruebas", prus, "prueba")):
        for x in sorted(set(tabla) - usados(campo)):
            mal.append(f"{x} ({que}) no lo cubre ningún requisito")
    return mal


# ------------------------------------------------------------------------------------------------ tablas
def celda(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def tabla(cab, filas):
    out = ["| " + " | ".join(cab) + " |", "|" + "|".join("---" for _ in cab) + "|"]
    out += ["| " + " | ".join(celda(c) for c in f) + " |" for f in filas]
    return "\n".join(out)


def resumen(t):
    reqs = t["requisitos"]
    cuenta = lambda campo, valores: ", ".join(f"{v} {sum(1 for r in reqs if r[campo] == v)}" for v in valores)
    tipos = Counter(r["tipo"] for r in reqs)
    return (f"*Tabla 2.1. Resumen de los {len(reqs)} requisitos.*\n\n" + tabla(
        ["Aspecto", "Reparto"],
        [["Prioridad", cuenta("prioridad", PRIORIDADES)],
         ["Método de verificación", cuenta("verificacion", METODOS)],
         ["Estado a " + t["fecha"], cuenta("estado", ESTADOS)],
         ["Tipo", ", ".join(f"{k} {v}" for k, v in sorted(tipos.items(), key=lambda kv: (-kv[1], kv[0])))]]))


def lista(t):
    filas = [[f"**{r['id']}**", r["nombre"], r["tipo"], r["prioridad"], r["verificacion"],
              ", ".join(r["capacidades"]), r["estado"]] for r in t["requisitos"]]
    return "*Tabla 2.2. Lista de requisitos.*\n\n" + tabla(
        ["ID", "Requisito", "Tipo", "Prioridad", "Verificación", "Capacidad", "Estado"], filas)


def matriz_capacidades(t):
    filas = []
    for cid, c in t["capacidades"].items():
        rs = [r["id"] for r in t["requisitos"] if cid in r["capacidades"]]
        filas.append([f"**{cid}**", c["nombre"], c["prioridad"], ", ".join(rs)])
    return "*Tabla 2.3. Trazabilidad hacia delante: de cada capacidad del CONOPS a sus requisitos.*\n\n" + tabla(
        ["Capacidad", "Nombre", "Prioridad", "Requisitos"], filas)


def matriz_directa(t):
    filas = [[f"**{r['id']}**", ", ".join(r["capacidades"]), ", ".join(r["componentes"]), ", ".join(r["pruebas"]),
              r["estado"]] for r in t["requisitos"]]
    return "*Tabla 2.4. Capacidad → requisito → componente → prueba.*\n\n" + tabla(
        ["Requisito", "Capacidad", "Componentes", "Pruebas", "Estado"], filas)


def matriz_inversa(t):
    comp = [[f"**{k}**", v["nombre"], ", ".join(r["id"] for r in t["requisitos"] if k in r["componentes"])]
            for k, v in t["componentes"].items()]
    pru = [[f"**{k}**", v["nombre"], ", ".join(r["id"] for r in t["requisitos"] if k in r["pruebas"])]
           for k, v in t["pruebas"].items()]
    return ("*Tabla 2.5. Trazabilidad hacia atrás: qué requisitos justifican cada componente.*\n\n"
            + tabla(["Componente", "Nombre", "Requisitos"], comp)
            + "\n\n*Tabla 2.6. Trazabilidad hacia atrás: qué requisitos verifica cada prueba.*\n\n"
            + tabla(["Prueba", "Nombre", "Requisitos"], pru))


def fichas(t):
    comps, prus, caps = t["componentes"], t["pruebas"], t["capacidades"]
    out = []
    for r in t["requisitos"]:
        out.append(f"#### {r['id']} · {r['nombre']}\n")
        out.append(tabla(["Campo", "Valor"], [
            ["Enunciado", r["texto"]],
            ["Tipo · prioridad", f"{r['tipo']} · {r['prioridad']}"],
            ["Criterio de aceptación", r["criterio"]],
            ["Método de verificación", r["verificacion"]],
            ["Origen (CONOPS)", "; ".join(f"{c} {caps[c]['nombre']}" for c in r["capacidades"])],
            ["Componentes", "; ".join(f"{c} {comps[c]['nombre']}" for c in r["componentes"])],
            ["Pruebas", "; ".join(f"{p} {prus[p]['nombre']}" for p in r["pruebas"])],
            ["Estado y evidencia", f"**{r['estado']}**. {r['evidencia']}"],
        ]))
        out.append("")
    return "\n".join(out).rstrip()


def matriz_verificacion(t):
    prus = t["pruebas"]
    filas = []
    for r in t["requisitos"]:
        lugar = "; ".join(f"{p} · {prus[p]['donde']}" for p in r["pruebas"])
        filas.append([f"**{r['id']}**", r["verificacion"], lugar, f"**{r['estado']}**. {r['evidencia']}"])
    return "*Tabla 8.1. Matriz de verificación: método, lugar y resultado de cada requisito.*\n\n" + tabla(
        ["Requisito", "Método", "Dónde se verifica", "Resultado"], filas)


def informe(t):
    filas = []
    for k, v in t["pruebas"].items():
        reqs = ", ".join(r["id"] for r in t["requisitos"] if k in r["pruebas"])
        filas.append([f"**{k}**", v["nombre"], v["tipo"], v["donde"], v.get("resultado", "—"), reqs])
    return "*Tabla 8.2. Informe de pruebas: qué se ha ejecutado, dónde y con qué resultado.*\n\n" + tabla(
        ["Prueba", "Qué comprueba", "Tipo", "Dónde", "Resultado", "Requisitos"], filas)


def no_cumplidos(t):
    filas = [[f"**{r['id']}**", r["nombre"], r["prioridad"], r["estado"], r["evidencia"]]
             for r in t["requisitos"] if r["estado"] != "Cumple"]
    return "*Tabla 8.3. Requisitos que aún no se cumplen del todo.*\n\n" + tabla(
        ["Requisito", "Nombre", "Prioridad", "Estado", "Qué falta"], filas)


BLOQUES = {
    "02_requisitos.md": {"resumen": resumen, "lista": lista, "capacidades": matriz_capacidades,
                         "directa": matriz_directa, "inversa": matriz_inversa, "fichas": fichas},
    "08_verificacion.md": {"matriz": matriz_verificacion, "informe": informe, "no-cumplidos": no_cumplidos},
}


def escribir(t):
    for nombre, bloques in BLOQUES.items():
        ruta = DOCS / nombre
        if not ruta.exists():
            print(f"(no existe {nombre}: se omite)")
            continue
        texto = ruta.read_text(encoding="utf-8")
        for marca, fn in bloques.items():
            patron = re.compile(rf"(<!-- inicio:{marca} -->\n)(?:.*?\n)?(<!-- fin:{marca} -->)", re.S)
            if not patron.search(texto):
                print(f"{nombre}: falta la marca «{marca}»")
                continue
            texto = patron.sub(lambda m: m.group(1) + fn(t) + "\n" + m.group(2), texto)
        ruta.write_text(texto, encoding="utf-8")
        print(f"Actualizado {nombre}")


def main():
    t = cargar()
    mal = comprobar(t)
    if mal:
        print("Trazabilidad con huecos:")
        for m in mal:
            print("  -", m)
    else:
        n = t["requisitos"]
        print(f"Trazabilidad completa: {len(t['capacidades'])} capacidades, {len(n)} requisitos, "
              f"{len(t['componentes'])} componentes, {len(t['pruebas'])} pruebas.")
    if "--comprobar" in sys.argv:
        sys.exit(1 if mal else 0)
    escribir(t)
    sys.exit(1 if mal else 0)


if __name__ == "__main__":
    main()
