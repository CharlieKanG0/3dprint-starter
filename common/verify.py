"""Mechanical checks every part runs before it is called done.

These are the "Verify before calling a part done" checks from AGENTS.md as
code, so a part script calls them instead of re-deriving each one inline.
Each `assert_*` raises AssertionError with the numbers that failed.
"""

import math
from dataclasses import dataclass

from build123d import GeomType
from OCP.BRepAdaptor import BRepAdaptor_Surface

from common import printer


def _layout_str(folder, name: str) -> str | None:
    """A module-level string constant `name` in <folder>/layout.py, read without running it; None if
    there is no layout.py, no such line, or the string is empty."""
    import ast
    from pathlib import Path

    layout = Path(folder) / "layout.py"
    if not layout.exists():
        return None
    value = None
    for node in ast.parse(layout.read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            value = node.value.value if isinstance(node.value, ast.Constant) else None
    return value.strip() if isinstance(value, str) and value.strip() else None


def layout_confirmed(folder) -> str | None:
    """The CONFIRMED string recorded in <folder>/layout.py, or None if there is no layout.py or it is
    still empty (the user has not picked a letter yet). Read without running layout.py."""
    return _layout_str(folder, "CONFIRMED")


def layout_open(folder) -> str | None:
    """The OPEN string in <folder>/layout.py: what the part is waiting on (a letter, a measurement, a
    test print), or None when nothing is. build_all prints it, so a part picked up in a new session
    says where it stopped."""
    return _layout_str(folder, "OPEN")


def layout_down(folder) -> str | None:
    """The DOWN string in <folder>/layout.py: the part axis pointing down when installed ("-X"), or None."""
    return _layout_str(folder, "DOWN")


def layout_earlier(folder) -> str | None:
    """The EARLIER string in <folder>/layout.py: what earlier parts for the same job did, each thing kept or
    dropped (with why), or "none". None while it is empty, or for a layout older than the rule."""
    return _layout_str(folder, "EARLIER")


def layout_moves(folder) -> str | None:
    """The MOVES string in <folder>/layout.py: each motion the part must give, the places it could happen, and
    which candidate uses which, or "none". None while it is empty, or for a layout older than the rule."""
    return _layout_str(folder, "MOVES")


def layout_pending(folder) -> bool:
    """True while <folder>/layout.py has a CONFIRMED line that is still empty: sketches drawn, the
    user's letter not in yet. (A part from before the sketch rule, with no CONFIRMED line, is not pending.)"""
    from pathlib import Path

    layout = Path(folder) / "layout.py"
    return layout.exists() and "\nCONFIRMED" in "\n" + layout.read_text() and layout_confirmed(folder) is None


def require_layout(script: str, exempt: str | None = None) -> None:
    """Refuse to build a part until its layout sketch exists AND the user has confirmed it.

    AGENTS.md step 0 as a check: parts/<name>/layout.py must have been run (a layout*.svg
    next to it) and must set, at module level,

        CONFIRMED = "B + toothed hinge, no pull-pin -- user, 2026-11-13"

    i.e. the letter the user picked, their corrections, and the date. Call it at the top of
    the part script: `require_layout(__file__)`. For a genuinely trivial part (a spacer, a
    washer) pass `exempt="why no sketch is needed"` -- the reason is printed on every build.
    """
    from pathlib import Path

    folder = Path(script).resolve().parent
    name = folder.name
    if exempt:
        print(f"{name}: layout sketch skipped -- {exempt}")
        return
    layout = folder / "layout.py"
    step0 = "AGENTS.md step 0: sketch lettered layouts in layout.py, show them, get the user's letter + corrections"
    assert layout.exists(), f"{name}: no layout.py -- {step0} (scripts/new.py creates it)."
    assert any(folder.glob("layout*.svg")), f"{name}: layout.py has never been run (no layout*.svg) -- {step0}."
    confirmed = layout_confirmed(folder)
    assert confirmed, (
        f"{name}: the layout is not confirmed -- {step0}, then set CONFIRMED in layout.py to their choice "
        f"(letter + corrections + date). Don't fill it in yourself before they answer.")
    # With lettered candidates on file (layout_a.svg, layout_b_side.svg, ...), the choice must name one of them.
    import re

    letters = sorted({m.group(1).upper() for f in folder.glob("layout_*.svg")
                      if (m := re.match(r"layout_([a-z])(?:_|\.svg$)", f.name))})
    if letters:
        assert confirmed.strip()[:1].upper() in letters, (
            f"{name}: CONFIRMED must start with the letter of a drawn candidate ({', '.join(letters)}), "
            f"got {confirmed.strip()[:30]!r} -- {step0}.")
    # A redesign may drop a feature, but never silently: no check can fail for a feature nobody drew.
    assert "\nEARLIER" not in "\n" + layout.read_text() or layout_earlier(folder), (
        f"{name}: EARLIER is empty in layout.py. Look for earlier parts doing the same job (parts/, parts/BACKLOG.md), "
        f"list what each feature of theirs was for, kept or dropped + why, and show the user the dropped ones. "
        f'No earlier part: EARLIER = "none".')
    # Candidates that only swap how a joint locks miss the design where an existing part does the moving.
    assert "\nMOVES" not in "\n" + layout.read_text() or layout_moves(folder), (
        f"{name}: MOVES is empty in layout.py. List each way the part must move or adjust, at least two places "
        f"each could happen (where it mounts; a fastener already there), and which candidate uses which. "
        f'No motion: MOVES = "none".')


@dataclass(frozen=True)
class CylinderAxis:
    """A cylindrical face's TRUE OCC axis (not Face.center(), which is wrong for
    partial/trimmed faces -- e.g. the end caps of a slot)."""

    radius: float
    x: float  # a point on the axis
    y: float
    z: float
    dx: float  # axis direction (unit)
    dy: float
    dz: float


def cylinder_axes(part) -> list[CylinderAxis]:
    out = []
    for face in part.faces().filter_by(GeomType.CYLINDER):
        cyl = BRepAdaptor_Surface(face.wrapped).Cylinder()
        ax = cyl.Axis()
        loc, d = ax.Location(), ax.Direction()
        out.append(CylinderAxis(cyl.Radius(), loc.X(), loc.Y(), loc.Z(), d.X(), d.Y(), d.Z()))
    return out


def assert_single_solid(part) -> None:
    """Catches stray blobs and broken booleans: exactly one solid, and OCC calls it valid.

    The validity half matters: an invalid solid (e.g. a boss fused with the same radius as the
    bar end under it, so the two cylinder walls coincide) still reports one solid and a plausible
    volume, passes every other check, then re-imports from STEP as an empty shell with no volume.
    """
    n = len(part.solids())
    assert n == 1, f"part is {n} solids, expected 1"
    assert part.is_valid, (
        "the solid is invalid (OCC is_valid=False): it would export to a STEP that re-imports with no solid. "
        "Usual cause: coincident faces in a fuse -- offset one of them by a fraction of a mm or change the radius")


def assert_bbox(part, size: tuple[float, float, float], tol: float = 0.01, on_bed: bool = True) -> None:
    """Bounding box matches the intended overall dimensions; `on_bed` also requires min Z == 0."""
    bb = part.bounding_box()
    got = (bb.size.X, bb.size.Y, bb.size.Z)
    assert all(abs(g - e) <= tol for g, e in zip(got, size)), (
        f"bounding box {got[0]:.2f} x {got[1]:.2f} x {got[2]:.2f}, expected {size}"
    )
    if on_bed:
        assert abs(bb.min.Z) <= tol, f"part's lowest point is Z={bb.min.Z:.3f}, expected 0 (print bed)"


def volume(shape) -> float:
    """Volume in mm^3, integrated to a tolerance. `Shape.volume` uses a fixed coarse integration that
    reads ~10% off on a body with a long spline outline (an organic plate)."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps

    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, props, 1e-6)
    return props.Mass()


def assert_volume(part, lo: float, hi: float) -> None:
    """A bad boolean often changes volume by an amount that's obvious at a glance."""
    v = volume(part)
    assert lo < v < hi, f"volume {v:.0f} mm^3 outside the expected {lo:.0f}-{hi:.0f}"


def assert_holes(part, radius: float, positions: list[tuple[float, float]], tol: float = 0.01) -> None:
    """Every cylinder of `radius` whose axis is vertical must sit exactly at `positions` (x, y).

    Slots work too: pass the centre of each rounded end. A hole split into two
    faces by a seam is counted once.
    """
    found = set()
    for c in cylinder_axes(part):
        if abs(c.radius - radius) <= tol and abs(abs(c.dz) - 1.0) <= 1e-6:
            found.add((round(c.x, 2), round(c.y, 2)))
    assert len(found) == len(positions), (
        f"expected {len(positions)} vertical holes of radius {radius}, found {len(found)}: {sorted(found)}"
    )
    for ex, ey in positions:
        assert any(abs(fx - ex) <= tol and abs(fy - ey) <= tol for fx, fy in found), (
            f"no hole of radius {radius} at ({ex}, {ey}); found {sorted(found)}"
        )


@dataclass(frozen=True)
class BedFit:
    angle_deg: int  # rotate about Z by this much for the smallest footprint
    width: float
    height: float
    bed: tuple[float, float]
    margin: float

    @property
    def fits(self) -> bool:
        return self.width <= self.bed[0] - 2 * self.margin and self.height <= self.bed[1] - 2 * self.margin

    def summary(self) -> str:
        return (
            f"Bed fit: rotate {self.angle_deg} deg -> {self.width:.0f} x {self.height:.0f} mm on a "
            f"{self.bed[0]:.0f} x {self.bed[1]:.0f} mm bed ({self.margin:g} mm margin/side): "
            + ("FITS" if self.fits else "DOES NOT FIT")
        )


def bed_fit(part, bed: tuple[float, float] = printer.BED, margin: float = printer.BED_MARGIN) -> BedFit:
    """Smallest-footprint rotation of the part about Z (any 0-179 degrees) on the bed (common/printer.py)."""
    pts = [(p.X, p.Y) for e in part.edges() for p in (e.position_at(i / 16) for i in range(17))]
    return fit_points(pts, bed, margin)


def fit_points(pts: list[tuple[float, float]], bed: tuple[float, float] = printer.BED,
               margin: float = printer.BED_MARGIN) -> BedFit:
    """`bed_fit` for any outline given as (x, y) points -- a CAD part's edges, or a mesh's hull
    (common/meshmod.py `mesh_bed_fit`).

    Picks the 0-179 deg rotation that maximizes worst-case clearance on the usable rectangular bed
    (tie-broken by smaller max span)."""
    usable_x = bed[0] - 2 * margin
    usable_y = bed[1] - 2 * margin
    best = None
    best_key = None
    for deg in range(180):
        a = math.radians(deg)
        c, s = math.cos(a), math.sin(a)
        xs = [x * c - y * s for x, y in pts]
        ys = [x * s + y * c for x, y in pts]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        key = (round(min(usable_x - w, usable_y - h), 6), round(-max(w, h), 6))
        if best_key is None or key > best_key:
            best_key = key
            best = (deg, w, h)
    return BedFit(best[0], best[1], best[2], bed, margin)
