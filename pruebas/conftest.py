"""Configuración común de las pruebas en Python: deja importar el código del gemelo y las herramientas."""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
for carpeta in (KIT / "python", KIT / "docs" / "herramientas"):
    if str(carpeta) not in sys.path:
        sys.path.insert(0, str(carpeta))
