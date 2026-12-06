"""Small standalone solids and print-orientation helpers shared by part scripts.

Everything here is built in build123d's algebra mode, outside any BuildPart
context, so nothing is auto-added at an unlocated position (CLAUDE.md house
rule) -- combine the results with +, - and &.
"""

import math

from build123d import (
    Align,
    Axis,
    Box,
    Cylinder,
    Location,
    Plane,
    Polyline,
    RegularPolygon,
    SlotCenterToCenter,
    extrude,
    make_face,
)


def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from its min/max corners."""
    return Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN, Align.MIN, Align.MIN)).moved(Location((x0, y0, z0)))


def cyl(r, xy, z0, z1):
    """Vertical cylinder of radius r at (x, y), from z0 up to z1."""
    return Cylinder(r, z1 - z0, align=(Align.CENTER, Align.CENTER, Align.MIN)).moved(Location((xy[0], xy[1], z0)))


def hex_prism(af, xy, z0, z1):
    """Vertical hex prism, `af` across flats -- a nut or bolt-head pocket."""
    return extrude(RegularPolygon(af / 2, 6, major_radius=False), amount=z1 - z0).moved(Location((xy[0], xy[1], z0)))


def y_slot(width, center_sep, xy, z0, z1):
    """Vertical slot running along Y: `width` wide, end centres `center_sep` apart."""
    sk = SlotCenterToCenter(center_sep, width, rotation=90)
    return extrude(sk, amount=z1 - z0).moved(Location((xy[0], xy[1], z0)))


def bottom_perimeter_chamfer(solid, length):
    """Chamfer the outer edges of the lowest face -- the bed-facing perimeter (CLAUDE.md)."""
    bottom = solid.faces().sort_by(Axis.Z)[0]
    return solid.chamfer(length, None, bottom.outer_wire().edges())


def flip_to_bed(p):
    """Top face down on the bed: rotate 180 about X (y -> -y, z -> -z), then min Z -> 0."""
    q = p.rotate(Axis.X, 180)
    return q.translate((0, 0, -q.bounding_box().min.Z))


def mirror_x(p):
    """Mirror across the YZ plane (x -> -x): the other hand of a handed part."""
    return p.mirror(Plane.YZ)


def _dedup_2d(pts, eps: float = 1e-4) -> list[tuple[float, float]]:
    out: list[tuple[float, float]] = []
    for p in pts:
        x, y = float(p[0]), float(p[1])
        if not out or math.hypot(x - out[-1][0], y - out[-1][1]) > eps:
            out.append((x, y))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= eps:
        out.pop()
    return out


def extrude_x(pts, x0: float, x1: float):
    """Extrude a closed YZ polygon `(y, z)` strictly across `[x0, x1]`, independent of CW/CCW winding."""
    clean = _dedup_2d(pts)
    f = make_face(Polyline(*[Plane.YZ.from_local_coords((y, z)) for y, z in clean], close=True))
    w = x1 - x0
    amt = w if f.faces()[0].normal_at().X > 0 else -w
    s = extrude(f, amount=amt).moved(Location((x0, 0.0, 0.0)))
    bb = s.bounding_box()
    assert abs(bb.min.X - x0) < 1e-3 and abs(bb.max.X - x1) < 1e-3, (
        f"extrude_x expected [{x0}, {x1}], got [{bb.min.X}, {bb.max.X}]"
    )
    return s


def extrude_y(pts, y0: float, y1: float):
    """Extrude a closed XZ polygon `(x, z)` strictly across `[y0, y1]`, independent of CW/CCW winding."""
    clean = _dedup_2d(pts)
    f = make_face(Polyline(*[Plane.XZ.from_local_coords((x, z)) for x, z in clean], close=True))
    d = y1 - y0
    amt = d if f.faces()[0].normal_at().Y > 0 else -d
    s = extrude(f, amount=amt).moved(Location((0.0, y0, 0.0)))
    bb = s.bounding_box()
    assert abs(bb.min.Y - y0) < 1e-3 and abs(bb.max.Y - y1) < 1e-3, (
        f"extrude_y expected [{y0}, {y1}], got [{bb.min.Y}, {bb.max.Y}]"
    )
    return s


def extrude_z(pts, z0: float, z1: float):
    """Extrude a closed XY polygon `(x, y)` strictly across `[z0, z1]`, independent of CW/CCW winding."""
    clean = _dedup_2d(pts)
    f = make_face(Polyline(*[Plane.XY.from_local_coords((x, y)) for x, y in clean], close=True))
    h = z1 - z0
    amt = h if f.faces()[0].normal_at().Z > 0 else -h
    s = extrude(f, amount=amt).moved(Location((0.0, 0.0, z0)))
    bb = s.bounding_box()
    assert abs(bb.min.Z - z0) < 1e-3 and abs(bb.max.Z - z1) < 1e-3, (
        f"extrude_z expected [{z0}, {z1}], got [{bb.min.Z}, {bb.max.Z}]"
    )
    return s
