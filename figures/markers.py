"""Enemy markers: 8 round tokens that lie on the table next to the board during a fight.

The skald says which enemy goes on which marker («a goblin on marker 3»). Players draw the
enemies on cardboard or thick paper and stick them into a slot; or they turn the marker over
and the big number faces up.

  - disc Ø 30 mm, 8 mm high, edges chamfered
  - three slots crossing in the middle (60° apart), running right through from edge to edge
    so the card may be wider than the marker; one width each for thick paper, thin and thick
    cardboard (SLOTS)
  - big number engraved on the bottom (reads correctly when the marker is turned over),
    small number twice on the side
  - digits are drawn as strokes in this script, no font needed

Output in druck/: marker_1.stl … marker_8.stl, markers_plate.stl (all eight on one plate) and
marker_slot_test.stl, a small strip with several slot widths to try your cardboard first.

    uv run --no-project --with 'manifold3d<4' --with numpy --with trimesh --with shapely \\
        python figures/markers.py
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import CrossSection, FillRule, Manifold
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

HERE = Path(__file__).parent
OUT = HERE / "druck"

COUNT = 8               # the game server allows at most 8 enemies per fight (MAX_GEGNER)
DIAMETER = 30.0         # smaller than the Arvlinge (Ø 37 mm), so enemies are easy to tell apart
HEIGHT = 8.0
CHAMFER_TOP = 0.8
CHAMFER_BOTTOM = 0.4    # also keeps the first layer (elephant's foot) inside the outline

# Nominal thickness of what goes into the slot (mm) and the play added to it.
SLOTS = (0.6, 1.2, 2.0)  # thick paper or photo card, thin cardboard, grey board
SLOT_PLAY = 0.2
SLOT_DEPTH = 5.0        # 3 mm of solid floor remain below the slots
SLOT_ANGLES = (0.0, 60.0, 120.0)

BIG_DIGIT = 16.0        # height of the number on the bottom
BIG_STROKE = 2.4
BIG_DEPTH = 0.8
UNDERLINED = {6}
SMALL_DIGIT = 4.5       # height of the numbers on the side
SMALL_STROKE = 0.9
SMALL_DEPTH = 0.6
SMALL_Z = 4.0           # centre height of the side numbers
SMALL_ANGLES = (90.0, 270.0)   # between the slots, opposite each other

PLATE_COLUMNS = 4
PLATE_GAP = 6.0

TEST_WIDTHS = (0.6, 0.9, 1.2, 1.6, 2.0)   # nominal; SLOT_PLAY is added
TEST_PITCH = 8.0
TEST_DEPTH = 14.0       # size of the strip across the slots
TEST_HEIGHT = HEIGHT

SEGMENTS = 96

# Digits as polylines on a grid 6 wide and 10 high (y up). Curved strokes are smoothed.
DIGITS: dict[int, list[tuple[bool, list[tuple[float, float]]]]] = {
    1: [(False, [(1.4, 7.8), (3.6, 10.0), (3.6, 0.0)]), (False, [(1.4, 0.0), (5.6, 0.0)])],
    2: [(True, [(0.8, 7.6), (1.4, 9.4), (3.0, 10.0), (4.6, 9.4), (5.2, 7.8), (4.7, 6.0), (2.5, 3.2)]),
        (False, [(2.5, 3.2), (0.6, 0.0), (5.4, 0.0)])],
    3: [(True, [(0.8, 9.0), (2.6, 10.0), (4.4, 9.6), (5.1, 8.0), (4.4, 6.0), (2.6, 5.4)]),
        (True, [(2.6, 5.4), (4.6, 4.8), (5.3, 2.8), (4.6, 0.6), (2.8, 0.0), (0.7, 0.8)])],
    4: [(False, [(4.0, 0.0), (4.0, 10.0), (0.5, 3.0), (5.6, 3.0)])],
    5: [(False, [(5.2, 10.0), (1.2, 10.0), (0.9, 5.5)]),
        (True, [(0.9, 5.5), (2.8, 6.3), (4.6, 5.8), (5.4, 3.4), (4.8, 1.0), (3.0, 0.0), (0.8, 0.8)])],
    6: [(True, [(4.8, 9.5), (3.2, 10.0), (1.6, 9.0), (0.7, 6.4), (0.6, 3.0), (1.3, 0.9), (3.0, 0.0),
                (4.7, 0.8), (5.4, 2.8), (4.8, 5.0), (3.0, 5.8), (1.4, 5.1), (0.6, 3.0)])],
    7: [(False, [(0.6, 10.0), (5.4, 10.0), (2.3, 0.0)])],
    8: [(True, [(3.0, 5.6), (1.3, 6.4), (0.9, 8.1), (1.6, 9.6), (3.0, 10.0), (4.4, 9.6), (5.1, 8.1),
                (4.7, 6.4), (3.0, 5.6), (1.0, 4.7), (0.4, 2.6), (1.2, 0.7), (3.0, 0.0), (4.8, 0.7),
                (5.6, 2.6), (5.0, 4.7), (3.0, 5.6)])],
}


def smooth(points: list[tuple[float, float]], rounds: int = 3) -> list[tuple[float, float]]:
    """Chaikin corner cutting; keeps the end points (and closes the line again if it was closed)."""
    p = np.array(points, dtype=float)
    closed = np.allclose(p[0], p[-1])
    for _ in range(rounds):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b]
        q.append(p[-1])
        p = np.array(q)
        if closed:
            p[0] = p[-1] = (p[1] + p[-2]) / 2
    return [tuple(x) for x in p]


def digit_shape(n: int, height: float, stroke: float, mirror: bool = False, underline: bool = False) -> Polygon:
    """The digit as a 2D shape, centred on (0, 0), `height` tall including the stroke; `underline` adds a bar below."""
    scale = (height - stroke) / 10.0
    lines = []
    for curved, pts in DIGITS[n]:
        pts = smooth(pts) if curved else pts
        lines.append(LineString([((x - 3.0) * scale * (-1 if mirror else 1), (y - 5.0) * scale) for x, y in pts]))
    if underline:
        y = -5.0 * scale - stroke * 1.4
        lines.append(LineString([(-2.0 * scale, y), (2.0 * scale, y)]))
    return unary_union([ln.buffer(stroke / 2, quad_segs=8) for ln in lines])


def cross_section(shape) -> CrossSection:
    polys = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
    rings = []
    for p in polys:
        p = orient(p, 1.0)
        rings.append(np.array(p.exterior.coords[:-1]))
        rings += [np.array(r.coords[:-1]) for r in p.interiors]
    return CrossSection(rings, fillrule=FillRule.EvenOdd)


def disc() -> Manifold:
    r = DIAMETER / 2
    profile = [(0, 0), (r - CHAMFER_BOTTOM, 0), (r, CHAMFER_BOTTOM), (r, HEIGHT - CHAMFER_TOP),
               (r - CHAMFER_TOP, HEIGHT), (0, HEIGHT)]
    return CrossSection([np.array(profile)]).revolve(SEGMENTS)


def slots() -> Manifold:
    length = DIAMETER + 4
    cut = Manifold()
    for width, angle in zip(SLOTS, SLOT_ANGLES):
        w = width + SLOT_PLAY
        box = Manifold.cube((length, w, SLOT_DEPTH + 1)).translate((-length / 2, -w / 2, HEIGHT - SLOT_DEPTH))
        cut += box.rotate((0, 0, angle))
    return cut


def big_number(n: int) -> Manifold:
    """Engraved into the bottom; mirrored so it reads correctly from below. A turned-over marker
    lies any way round, so 6 gets a bar below (it would read as 9 upside down)."""
    shape = digit_shape(n, BIG_DIGIT, BIG_STROKE, mirror=True, underline=n in UNDERLINED)
    return cross_section(shape).extrude(BIG_DEPTH + 0.5).translate((0, 0, -0.5))


def small_number(n: int, angle: float) -> Manifold:
    """Engraved into the side wall, upright, read from outside."""
    r = DIAMETER / 2
    depth = SMALL_DEPTH + 0.3   # the wall is curved: a bit more at the centre so the edges are deep enough
    m = cross_section(digit_shape(n, SMALL_DIGIT, SMALL_STROKE, mirror=True)).extrude(depth + 1)
    # the digit lies in XY and is extruded along +z; turn it so x stays x, y becomes z, extrusion points inwards (-y).
    # Seen from outside (from +y, looking towards -y) +x is on the left, hence mirrored.
    m = m.rotate((90, 0, 0)).translate((0, r + 1, SMALL_Z))
    return m.rotate((0, 0, angle - 90))


def marker(n: int) -> Manifold:
    m = disc() - slots() - big_number(n)
    for a in SMALL_ANGLES:
        m -= small_number(n, a)
    return m


def slot_test() -> Manifold:
    length = TEST_PITCH * (len(TEST_WIDTHS) + 1)
    strip = Manifold.cube((length, TEST_DEPTH, TEST_HEIGHT))
    for i, width in enumerate(TEST_WIDTHS):
        w = width + SLOT_PLAY
        x = TEST_PITCH * (i + 1)
        strip -= Manifold.cube((w, TEST_DEPTH + 2, SLOT_DEPTH + 1)).translate((x - w / 2, -1, TEST_HEIGHT - SLOT_DEPTH))
        # one dot per slot on the front, so the widths can be told apart: 1 dot = thinnest
        for k in range(i + 1):
            z = 1.6 + k * 1.3
            dot = Manifold.cylinder(1.0, 0.5, circular_segments=16).rotate((-90, 0, 0)).translate((x, -0.5, z))
            strip -= dot.translate((-TEST_PITCH / 2, 0, 0))
    return strip


def check(n: int, m: Manifold) -> list[str]:
    warnings = []
    if m.status().name != "NoError" or m.genus() != 0:
        warnings.append(f"marker {n}: not a clean solid (genus {m.genus()})")
    lo, hi = m.bounding_box()[:3], m.bounding_box()[3:]
    if max(hi[i] - lo[i] for i in range(3)) > 250:
        warnings.append(f"marker {n}: does not fit the printer")
    if HEIGHT - SLOT_DEPTH < 2.5:
        warnings.append("slots too deep: less than 2.5 mm floor")
    if BIG_DEPTH > HEIGHT - SLOT_DEPTH - 1.5:
        warnings.append("big number too deep: it would cut into the slots")
    if BIG_DIGIT / 2 + 1.5 > DIAMETER / 2:
        warnings.append("big number too large for the disc")
    return warnings


def to_trimesh(m: Manifold) -> trimesh.Trimesh:
    mesh = m.to_mesh()
    return trimesh.Trimesh(np.array(mesh.vert_properties)[:, :3], np.array(mesh.tri_verts), process=True)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    warnings = []
    plate = Manifold()
    pitch = DIAMETER + PLATE_GAP
    for n in range(1, COUNT + 1):
        m = marker(n)
        warnings += check(n, m)
        to_trimesh(m).export(OUT / f"marker_{n}.stl")
        col, row = (n - 1) % PLATE_COLUMNS, (n - 1) // PLATE_COLUMNS
        plate += m.translate((col * pitch, -row * pitch, 0))
    to_trimesh(plate).export(OUT / "markers_plate.stl")
    to_trimesh(slot_test()).export(OUT / "marker_slot_test.stl")
    lo, hi = np.array(plate.bounding_box()[:3]), np.array(plate.bounding_box()[3:])
    print(f"markers: {COUNT} × Ø {DIAMETER:g} × {HEIGHT:g} mm, {marker(1).volume() / 1000:.1f} cm³ each; "
          f"plate {hi[0] - lo[0]:.0f} × {hi[1] - lo[1]:.0f} mm")
    print("slots (nominal + play): " + ", ".join(f"{w:g}+{SLOT_PLAY:g}" for w in SLOTS))
    for w in warnings:
        print("WARNING:", w)


if __name__ == "__main__":
    main()
