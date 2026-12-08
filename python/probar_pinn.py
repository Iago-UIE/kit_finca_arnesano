"""Entrena solo la PINN y guarda su figura (arándano, 1-12 de septiembre, con 3 días escondidos).

Uso (desde la carpeta python/, necesita PyTorch):
    python probar_pinn.py              2 semillas, unos 30-60 s cada una en CPU
    python probar_pinn.py --semillas 1

Qué hace:
1. Coge la humedad horaria del arándano mientras se seca tras el último riego.
2. Esconde 3 días enteros: la PINN no los ve.
3. Entrena una red neuronal θ(t) que tiene que pasar por las medidas y, a la vez, cumplir en todo
   momento (también en los huecos) la ecuación de secado dθ/dt = -(c1·x + c2·x²)·ET0, x = θ/100.
4. Compara lo que reconstruye en los días escondidos con lo medido, con la interpolación lineal
   y con los modelos FAO-56 y SINDy, y dice qué coeficientes c1 y c2 ha aprendido.
Salida: resultados/pinn_huecos.png y los números en pantalla.
"""
import argparse
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

from datos import horario, leer_csv, meteo_horaria         # noqa: E402
from entrenar_gemelo import experimento_pinn, figura_pinn  # noqa: E402

AQUI = Path(__file__).resolve().parent


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--semillas", type=int, default=2, help="cuántas veces se entrena (se promedia)")
    ap.add_argument("--csv", default=str(AQUI.parent / "datos" / "finca_arnesano_10min.csv"))
    args = ap.parse_args()

    import torch
    torch.set_num_threads(max(1, min(4, torch.get_num_threads())))
    print("Leyendo datos y calculando la ET0…")
    df = leer_csv(args.csv)
    h5 = horario(df, 5, meteo_horaria(df))
    print(f"Entrenando la PINN ({args.semillas} semilla(s), 3.000 iteraciones cada una)…")
    exp = experimento_pinn(h5, semillas=tuple(range(args.semillas)))

    print(f"\nDías escondidos: {', '.join(f'{a} → {b}' for a, b in exp['huecos'])} ({exp['horas_ocultas']} horas con dato)")
    print("Error al reconstruirlos (RMSE, puntos de humedad; menos es mejor):")
    for k in ("lineal", "FAO-56", "SINDy", "PINN"):
        print(f"   {k:8s} {exp['rmse_huecos'][k]:.2f}")
    print("\nEcuación que ha aprendido la PINN (θ en tanto por uno, resultado en puntos por hora):")
    for i, p in enumerate(exp["pinn_params"]):
        print(f"   semilla {i}: dθ/dt = {p['θ·ET0']:.3f}·θ·ET0 {p['θ²·ET0']:+.3f}·θ²·ET0")
    print(f"SINDy con los mismos datos: {exp['sindy']}")
    out = AQUI / "resultados"
    out.mkdir(exist_ok=True)
    figura_pinn(exp, out / "pinn_huecos.png")
    print(f"\nFigura: {out / 'pinn_huecos.png'}")


if __name__ == "__main__":
    main()
