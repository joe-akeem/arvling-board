"""Figuren aus Meshy druckfertig machen.

Für jede STL in diesem Ordner:
  - hat die Figur keinen Sockel, bekommt sie einen runden wie der Zwerg
    (Ø 37 mm, 4.5 mm hoch, leicht verjüngt, oben gerundet, darauf Kopfsteinpflaster),
    die Füsse stehen 0.9 mm tief darin, damit Figur und Sockel ein Körper werden
  - auf 50 mm Gesamthöhe skaliert (HOEHE, pro Figur HOEHE_EIGEN)
  - unten eine flache Vertiefung für den NFC-Sticker (Ø 24 mm, 0.4 mm tief)
  - Ergebnis in druck/<Name>.stl

Ein Sockel gilt als vorhanden, wenn der unterste Millimeter eine einzige
Fläche von mindestens Ø 28 mm ist.

    uv run --no-project --with 'manifold3d<4' --with numpy --with trimesh --with scipy \\
        --with shapely --with rtree --with networkx python figures/figuren.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold, Mesh

HIER = Path(__file__).parent
AUS = HIER / "druck"

HOEHE = 50.0            # ganze Figur samt Sockel, wie der Zwerg; die Figur wird darauf skaliert
# abweichende Gesamthöhe pro Datei (Stamm des Namens); None = Grösse aus Meshy, nicht skalieren
# (borin hat einen eigenen Sockel, funki die Standardhöhe)
HOEHE_EIGEN: dict[str, float | None] = {
    "mimi": 45.0,      # Halbling-Kind, absichtlich die kleinste
    "seraina": 55.0,   # Menschenkind: grösser als Gnom und Zwerg, kleiner als Lyra
    "nala": 60.0,      # Tiefling im Teenageralter
    "lyra": None,      # Elfe, 65.5 mm aus Meshy plus Sockel
    "aurel": 70.0,     # Drachenblütiger
    "urs": None,       # Goliath, 70 mm aus Meshy plus Sockel: die grösste
    # Spielleiter sitzen; 50 mm wirkte zu klein
    "spielleiter_abenteuer": 60.0,
    "spielleiter_romanze": 60.0,
    "spielleiter_explizit": 60.0,
}
SOCKEL_D = 37.0        # unten, passt auf die Felder des Runenkreises (Ø 40)
SOCKEL_D_OBEN = 35.8    # Ende der Verjüngung, darüber die Rundung
SOCKEL_H = 4.5
SOCKEL_RUNDUNG = 1.2    # Radius der oberen Kante
EINSINKEN = 0.9         # so tief stehen die Füsse unter dem höchsten Stein
STANDFLAECHE_D = SOCKEL_D_OBEN - 2 * SOCKEL_RUNDUNG   # flache Oberseite
# Kopfsteinpflaster wie beim Zwerg: Steine (Voronoi-Zellen) innerhalb eines glatten Rands
PFLASTER = True
PFLASTER_D = STANDFLAECHE_D - 1.2   # innerhalb davon liegen die Steine, aussen der Rand
STEIN = 6.0             # mittlere Grösse eines Steins
FUGE = 0.7              # Breite der Fugen
FUGE_Z = 3.8            # Boden der Fugen
STEIN_Z = (4.1, SOCKEL_H)   # Oberseite der Steine, zufällig dazwischen
STEIN_ECKE = 0.8        # Radius der Ecken von oben gesehen
STEIN_SCHRAEG = 0.45   # so weit springt die Oberkante eines Steins zurück
SOCKEL_MIN_D = 28.0     # kleiner reicht nicht für den Sticker
STICKER_D, STICKER_TIEFE = 24.0, 0.4
FELD_D = 40.0
DREIECKE, DREIECKE_MAX = 100_000, 150_000   # mehr hat eine Figur ohne Remesh in Meshy; wird reduziert


def kanten_flicken(m: trimesh.Trimesh) -> None:
    """Flächen an Kanten, die nicht genau zwei Flächen haben, entfernen und die Löcher schliessen."""
    m.merge_vertices()
    m.update_faces(m.unique_faces())
    m.update_faces(m.nondegenerate_faces())
    m.remove_unreferenced_vertices()
    for _ in range(6):
        _, inv, anzahl = np.unique(np.sort(m.edges, axis=1), axis=0, return_inverse=True, return_counts=True)
        schlecht = anzahl[inv.ravel()] != 2
        if not schlecht.any():
            break
        behalten = np.ones(len(m.faces), bool)
        behalten[np.unique(m.edges_face[schlecht])] = False
        m.update_faces(behalten)
        m.remove_unreferenced_vertices()
        trimesh.repair.fill_holes(m)
    trimesh.repair.fix_winding(m)
    trimesh.repair.fix_normals(m)


def laden(pfad: Path) -> trimesh.Trimesh:
    """Lädt die Figur; ohne Remesh in Meshy (über DREIECKE_MAX) wird sie geflickt und reduziert."""
    m = trimesh.load(pfad, force="mesh")
    if not m.is_watertight or not m.is_winding_consistent:
        kanten_flicken(m)
    if not m.is_watertight:
        raise SystemExit(f"{pfad.name}: Netz hat Löcher, in Meshy zuerst Remesh (Dreieck, 100K)")
    if len(m.faces) > DREIECKE_MAX:              # reduzieren, bleibt wasserdicht
        ganz = manifold(m.vertices, m.faces)
        for anteil in (0.0002, 0.0003, 0.0004, 0.0006, 0.0008, 0.001, 0.0015):
            red = ganz.simplify(m.extents[2] * anteil)   # Abweichung höchstens Anteil der Höhe
            if red.num_tri() <= DREIECKE * 1.1:
                break
        out = red.to_mesh()
        # process=False: Punkte, die sich nur berühren, nicht zusammenlegen (sonst gilt das Netz als undicht)
        m = trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts), process=False)
    if not m.is_watertight:
        raise SystemExit(f"{pfad.name}: Netz hat Löcher, in Meshy zuerst Remesh (Dreieck, 100K)")
    return m


def schnitt(m: trimesh.Trimesh, z: float):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return []
    p, matrix = s.to_2D()
    # to_2D dreht nicht, verschiebt aber: zurück in Weltkoordinaten
    from shapely import affinity
    return [affinity.affine_transform(poly, [matrix[0, 0], matrix[0, 1], matrix[1, 0], matrix[1, 1],
                                             matrix[0, 3], matrix[1, 3]]) for poly in p.polygons_full]


def hat_sockel(m: trimesh.Trimesh) -> bool:
    polys = schnitt(m, m.bounds[0, 2] + 0.5)
    return len(polys) == 1 and 2 * math.sqrt(polys[0].area / math.pi) >= SOCKEL_MIN_D


def fussabdruck(m: trimesh.Trimesh):
    """Alles, was in den untersten 3 mm steht (Füsse, Saum, Stab)."""
    from shapely.ops import unary_union
    z0 = m.bounds[0, 2]
    return unary_union([p for h in np.arange(0.2, 3.0, 0.4) for p in schnitt(m, z0 + h)])


def manifold(v: np.ndarray, f: np.ndarray) -> Manifold:
    return Manifold(Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))


def sockel() -> Manifold:
    """Profil um die z-Achse gedreht: verjüngt, oben gerundet."""
    r0, r1, h, k = SOCKEL_D / 2, SOCKEL_D_OBEN / 2, SOCKEL_H, SOCKEL_RUNDUNG
    pkt = [(0, 0), (r0, 0), (r1, h - k)]
    for i in range(1, 9):                       # Viertelkreis um (r1 - k, h - k)
        a = math.radians(90 * i / 8)
        pkt.append((r1 - k + k * math.cos(a), h - k + k * math.sin(a)))
    pkt.append((0, h))
    return Manifold.revolve(CrossSection([pkt]), 96)


def pflaster(seed: int) -> Manifold:
    """Steine innerhalb von PFLASTER_D: Voronoi-Zellen, um die halbe Fuge geschrumpft,
    mit schräger Oberkante und zufälliger Höhe. Gleiche Datei gibt gleiches Pflaster."""
    from shapely import voronoi_polygons
    from shapely.geometry import MultiPoint, Point
    from shapely.geometry.polygon import orient
    rng = np.random.default_rng(seed)
    r = PFLASTER_D / 2
    pkt: list[tuple[float, float]] = []
    for _ in range(4000):                       # Punkte mit Mindestabstand (Poisson-Scheibe)
        p = rng.uniform(-r - STEIN, r + STEIN, 2)
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (0.8 * STEIN) ** 2 for q in pkt):
            pkt.append((float(p[0]), float(p[1])))
    kreis = Point(0, 0).buffer(r, 64)
    steine = []
    for zelle in voronoi_polygons(MultiPoint(pkt)).geoms:
        stein = (zelle.intersection(kreis).buffer(-FUGE / 2 - STEIN_ECKE, join_style="mitre")
                 .buffer(STEIN_ECKE, 6).simplify(0.05))   # Ecken gerundet
        if stein.is_empty or stein.area < 2.0 or stein.geom_type != "Polygon":
            continue
        stein = orient(stein, 1.0)               # gegen den Uhrzeigersinn, sonst ist die Fläche leer
        c = stein.centroid
        umriss = [(x - c.x, y - c.y) for x, y in list(stein.exterior.coords)[:-1]]
        breite = 2 * math.sqrt(stein.area / math.pi)
        oben = rng.uniform(*STEIN_Z)
        h = oben - FUGE_Z + 0.2
        skala = max(0.5, 1 - 2 * STEIN_SCHRAEG / breite)
        unten = Manifold.extrude(CrossSection([umriss]), h * 0.4)
        kuppe = Manifold.extrude(CrossSection([umriss]), h * 0.6, scale_top=(skala, skala)).translate([0, 0, h * 0.4])
        steine.append((unten + kuppe).translate([c.x, c.y, FUGE_Z - 0.2]))
    return Manifold.compose(steine)


def sockel_mit_pflaster(seed: int) -> Manifold:
    s = sockel()
    if not PFLASTER:
        return s
    mulde = Manifold.cylinder(SOCKEL_H, PFLASTER_D / 2, PFLASTER_D / 2, 96).translate([0, 0, FUGE_Z])
    return (s - mulde) + pflaster(seed)


def sticker_vertiefung(x: float, y: float) -> Manifold:
    return Manifold.cylinder(STICKER_TIEFE + 0.01, STICKER_D / 2, STICKER_D / 2, 96).translate([x, y, -0.01])


def bearbeiten(pfad: Path) -> list[str]:
    hinweise = []
    m = laden(pfad)
    hoehe = HOEHE_EIGEN.get(pfad.stem, HOEHE)
    mit_sockel = hat_sockel(m)
    if hoehe is None:
        faktor = 1.0
    else:
        ziel = hoehe if mit_sockel else hoehe - SOCKEL_H + EINSINKEN
        faktor = ziel / m.extents[2]
    if abs(faktor - 1) > 0.001:
        m.apply_scale(faktor)
        hinweise.append(f"auf {hoehe:.1f} mm Gesamthöhe skaliert (Faktor {faktor:.3f})")
    v = np.asarray(m.vertices, np.float64)
    if mit_sockel:
        unten = schnitt(m, m.bounds[0, 2] + 0.5)[0]
        cx, cy = unten.centroid.x, unten.centroid.y
        v = v - [cx, cy, m.bounds[0, 2]]
        d = 2 * math.sqrt(unten.area / math.pi)
        quer = SOCKEL_D / d                     # waagrecht auf den Durchmesser der anderen Sockel
        v = v * [quer, quer, 1.0]
        teil = manifold(v, m.faces)
        hinweise.append(f"eigener Sockel Ø {d:.1f} mm, waagrecht auf Ø {SOCKEL_D:.1f} mm gebracht (Faktor {quer:.3f})")
        if abs(quer - 1) > 0.05:
            hinweise.append("WARNUNG: eigener Sockel weicht stark ab, die Figur wird sichtbar schmaler oder breiter")
    else:
        from shapely import minimum_bounding_circle, minimum_bounding_radius
        fuss = fussabdruck(m)
        mitte = minimum_bounding_circle(fuss).centroid
        r = minimum_bounding_radius(fuss)
        v = v - [mitte.x, mitte.y, m.bounds[0, 2] - (SOCKEL_H - EINSINKEN)]
        seed = sum(pfad.stem.encode())
        teil = sockel_mit_pflaster(seed) + manifold(v, m.faces)
        hinweise.append(f"Sockel ergänzt, Füsse in einem Kreis von Ø {2 * r:.1f} mm")
        if 2 * r > SOCKEL_D_OBEN:
            hinweise.append(f"WARNUNG: Füsse ragen über den Sockel (Ø {SOCKEL_D_OBEN:.1f}), Figur kleiner skalieren")
        elif 2 * r > STANDFLAECHE_D:   # in der Rundung, steckt aber noch im Sockel
            hinweise.append(f"Hinweis: Füsse reichen in die gerundete Kante (flach bis Ø {STANDFLAECHE_D:.1f}), "
                            "stehen aber nicht über")
    teil -= sticker_vertiefung(0, 0)
    if teil.status().name != "NoError" or teil.is_empty():
        raise SystemExit(f"{pfad.name}: Fehler beim Zusammenfügen ({teil.status().name})")
    out = teil.to_mesh()
    ergebnis = trimesh.Trimesh(np.asarray(out.vert_properties)[:, :3], np.asarray(out.tri_verts))
    teile = ergebnis.split(only_watertight=False)
    if len(teile) > 1:                          # winzige Hohlräume aus dem Netz der Figur weglassen
        ergebnis = trimesh.util.concatenate([t for t in teile if abs(t.volume) >= 1.0])
    ergebnis.merge_vertices()
    if not ergebnis.is_watertight:               # Flächen, die sich nur in einer Kante berühren
        kanten_flicken(ergebnis)
        if not ergebnis.is_watertight:
            hinweise.append("WARNUNG: Ergebnis nicht ganz dicht, Bambu Studio meldet evtl. Fehler")
    AUS.mkdir(exist_ok=True)
    ziel = AUS / pfad.name
    ergebnis.export(ziel)
    g = ergebnis.extents
    hinweise.insert(0, f"{g[0]:.0f} x {g[1]:.0f} x {g[2]:.0f} mm, {ergebnis.volume / 1000:.1f} cm³, "
                       f"{len(ergebnis.faces)} Dreiecke")
    return hinweise


def main(argv: list[str]) -> None:
    dateien = [Path(a) for a in argv] or sorted(HIER.glob("*.stl"))
    for pfad in dateien:
        print(f"{pfad.name}:")
        for h in bearbeiten(pfad):
            print(f"  {h}")
        print(f"  -> {(AUS / pfad.name).relative_to(HIER.parent.parent)}")


if __name__ == "__main__":
    main(sys.argv[1:])
