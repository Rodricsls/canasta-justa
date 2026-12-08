"""Punto de entrada del worker: corre los scrapers de CADENAS_ACTIVAS.

Esqueleto inicial: el carril Nube y datos implementa un scraper por cadena (F10), solo para
sitios cuyos términos de uso y robots.txt lo permitan.
"""

import os


def cadenas_activas() -> list[str]:
    return [c.strip() for c in os.environ.get("CADENAS_ACTIVAS", "").split(",") if c.strip()]


def main() -> int:
    cadenas = cadenas_activas()
    if not cadenas:
        print("CADENAS_ACTIVAS está vacío: no hay scrapers que correr.")
        return 0
    for cadena in cadenas:
        print(f"[{cadena}] scraper aún no implementado (F10).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
