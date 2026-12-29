"""Druckfertige Figuren als kleine 3D-Modelle für Websites (3D-Ansicht im Browser).

Für jede Figur in WEB aus druck/<Name>.stl:
  - von Z oben (STL, Bambu Studio) auf Y oben (glTF) gedreht, Masse bleiben in mm
  - als GLB gespeichert, dann mit gltfpack auf die Hälfte der Dreiecke vereinfacht
    und komprimiert (meshopt), von 5 MB auf etwa 150 KB
  - Ergebnis in web/<Name>.glb (nicht in git; das Portal holt sie aus einem Release)

Vorher druck/ mit figuren.py erzeugen. gltfpack kommt über npx (Node nötig).

    uv run --no-project --with numpy --with trimesh python figures/web_modelle.py
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh

HIER = Path(__file__).parent
EIN = HIER / "druck"
AUS = HIER / "web"

WEB = ["funki", "mimi", "borin", "seraina", "urs", "nala", "lyra", "aurel",
       "spielleiter_abenteuer", "spielleiter_romanze",
       "spielleiter_explizit"]
ANTEIL = 0.5            # so viele Dreiecke bleiben (etwa 50 000 von 105 000)
GLTFPACK = "gltfpack@1.3.0"


def umwandeln(name: str) -> None:
    stl = EIN / f"{name}.stl"
    if not stl.exists():
        sys.exit(f"{stl} fehlt, zuerst figuren.py laufen lassen")
    netz = trimesh.load(stl)
    netz.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    with tempfile.TemporaryDirectory() as tmp:
        roh = Path(tmp) / f"{name}.glb"
        netz.export(roh)
        ziel = AUS / f"{name}.glb"
        subprocess.run(["npx", "-y", GLTFPACK, "-i", str(roh), "-o", str(ziel),
                        "-si", str(ANTEIL), "-cc"], check=True, capture_output=True)
    print(f"{name}: {len(netz.faces)} Dreiecke → {ziel.stat().st_size // 1024} KB")


def main() -> None:
    AUS.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or WEB:
        umwandeln(name)


if __name__ == "__main__":
    main()
