"""Ejecuta SINDy sobre un sector y enseña la ecuación que descubre.

Uso (desde la carpeta python/):
    python ver_sindy.py                     arándano (S5), su secado de septiembre
    python ver_sindy.py --sector 4          calabacín, del 20-jul al 27-sep
    python ver_sindy.py --sector 5 --desde 2025-09-01 --hasta "2025-09-04 23:00"

Es lo mismo que hace entrenar_gemelo.py para cada sector, pero solo SINDy y explicado paso a paso.
"""
import argparse
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from datos import SECTORES, horario, leer_csv, meteo_horaria, tramos  # noqa: E402
from entrenar_gemelo import DESPLIEGUE                                  # noqa: E402
from modelos import SINDySuelo                                          # noqa: E402

AQUI = Path(__file__).resolve().parent


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sector", type=int, default=5, choices=[1, 2, 4, 5])
    ap.add_argument("--desde")
    ap.add_argument("--hasta")
    ap.add_argument("--csv", default=str(AQUI.parent / "datos" / "finca_arnesano_10min.csv"))
    args = ap.parse_args()
    n = args.sector
    desde = args.desde or DESPLIEGUE[n][0]
    hasta = args.hasta or DESPLIEGUE[n][1]

    print(f"1. Leo el CSV y calculo la ET0 FAO-56 de cada hora…")
    df = leer_csv(args.csv)
    h = horario(df, n, meteo_horaria(df))
    segs = tramos(h, desde, hasta)
    print(f"2. Sector {n} ({SECTORES[n]['cultivo']}), del {desde} al {hasta}: "
          f"{len(segs)} tramos continuos, {sum(len(s) for s in segs)} horas con dato.")

    m = SINDySuelo().ajustar(segs)
    candidatos = SINDySuelo._nombres(segs)
    poco_peso = [t for t in candidatos if t not in m.coef and t not in m.descartados]
    print(f"3. Términos candidatos: {', '.join(candidatos)}")
    print(f"4. Horas limpias usadas para ajustar: {m.n_horas}")
    print(f"5. Quitados por la regresión dispersa (explican muy poco): {', '.join(poco_peso) or 'ninguno'}")
    print(f"6. Quitados por la física (harían que la ET moje o que el riego seque): "
          f"{', '.join(m.descartados) or 'ninguno'}")
    print()
    print(f"   ECUACIÓN DESCUBIERTA:  {m.ecuacion()}")
    print()
    print("   Cómo leerla: dentro de cada término θ va en tanto por uno (0,60 = 60 %), ET0 en mm/h,")
    print("   q en litros/hora y P en mm/h; el resultado son puntos de humedad por hora.")
    for th, e, texto in ((60, 0.5, "mediodía de verano"), (60, 0.02, "de noche"), (30, 0.5, "mediodía, suelo más seco")):
        print(f"   Con la humedad al {th} % y ET0 = {e} mm/h ({texto}): {m.f(th, e, 0, 0):+.2f} puntos por hora")
    if "q" in m.coef or "θ·q" in m.coef:
        litros = SECTORES[n]["caudal"] * 60
        print(f"   Con la válvula abierta una hora ({litros:.0f} L) al 60 %: {m.f(60, 0.5, litros, 0):+.2f} puntos por hora")
    if not m.coef:
        print("   SINDy no ha encontrado ningún término que explique los cambios: aquí la humedad casi no se mueve.")


if __name__ == "__main__":
    main()
