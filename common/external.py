"""Check a design made in another CAD app (SolidCraft, Fusion, Onshape...) with this repo's checks.

A design built elsewhere arrives as files, not a script: one STEP per printed piece (as modelled,
in its assembled position) and one 3MF/STL per piece laid on its print face. An assembly script
(assemblies/<name>/<name>.py) loads them with these helpers and checks them against things/ and
common/assembly.py like any part -- overlaps, gaps, slots, every position of a moving joint:

    base = load_step("solidcraft/<name>/<piece>.step")          # one valid solid, or a clear error
    check_print_file("solidcraft/<name>/<piece>.3mf")            # one watertight body, flat on Z=0, fits the bed
    arm45 = rotate_about(arm, origin=(0, 0, 62), axis=(1, 0, 0), deg=45)
    assert_click_mesh("tilt", fixed=cheek, moving=arm, origin=(0, 0, 62), axis=(1, 0, 0), pitch_deg=15)

The files stay the source of truth: re-export them from the other app and re-run the assembly.
Nothing here knows about any one design.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from build123d import Axis, Location, Shape, import_step

from common import printer
from common.assembly import overlap_volume
from common.project import ROOT
from common.verify import assert_single_solid, volume

BED_TOL = 0.05  # mm: a laid-flat mesh's lowest point must be this close to Z = 0


def _path(path) -> Path:
    p = Path(path)
    return p if p.is_absolute() else ROOT / p


def load_step(path) -> Shape:
    """The one solid in a STEP exported by another app. Asserts exactly one valid solid (a STEP that
    re-imports as shells, or with a stray second body, fails here rather than passing every overlap
    check against nothing) and prints its volume and bounding box."""
    p = _path(path)
    shape = import_step(str(p))
    solids = shape.solids()
    assert solids, f"{p.name}: no solid in the STEP (shells only?) -- re-export it as a solid body"
    solid = solids[0] if len(solids) == 1 else shape
    assert_single_solid(solid)
    bb = solid.bounding_box()
    print(f"{p.name}: 1 valid solid, {volume(solid):.0f} mm^3, "
          f"{bb.size.X:.1f} x {bb.size.Y:.1f} x {bb.size.Z:.1f} mm")
    return solid


def check_print_file(path, bed=printer.BED, min_contact: float = 100.0):
    """A 3MF/STL laid on its print face, ready for the slicer: one watertight body, lowest point on
    Z = 0, at least `min_contact` mm^2 of it flat on the bed, and it fits the bed (prints the
    rotation if it needs one). Returns the mesh."""
    from common.meshmod import health, load_model, mesh_bed_fit

    p = _path(path)
    mesh = load_model(p, place=False)
    h = health(mesh)
    assert h.bodies == 1, f"{p.name}: {h.bodies} separate bodies -- expected one piece per file"
    assert h.watertight, f"{p.name}: not watertight -- the slicer may misread it; re-export or repair"
    zmin = float(mesh.bounds[0][2])
    assert abs(zmin) <= BED_TOL, f"{p.name}: lowest point at Z = {zmin:.2f}, not on the bed -- lay it on its print face"
    down = mesh.face_normals[:, 2] < -0.999
    on_bed = np.all(np.abs(mesh.vertices[mesh.faces][:, :, 2] - zmin) <= BED_TOL, axis=1)
    contact = float(mesh.area_faces[down & on_bed].sum())
    assert contact >= min_contact, f"{p.name}: only {contact:.0f} mm^2 flat on the bed (want >= {min_contact:.0f})"
    fit = mesh_bed_fit(mesh, bed)
    assert fit.fits, f"{p.name}: does not fit the {bed[0]:.0f} x {bed[1]:.0f} bed"
    turn = f", turn {fit.angle_deg:.0f} deg" if fit.angle_deg else ""
    print(f"{p.name}: prints flat, {h.size[0]:.0f} x {h.size[1]:.0f} x {h.size[2]:.0f} mm, "
          f"{contact:.0f} mm^2 on the bed, fits{turn}")
    return mesh


def rotate_about(shape: Shape, origin, axis, deg: float) -> Shape:
    """Copy of `shape` turned `deg` degrees about the line through `origin` along `axis` (right hand)."""
    # moved(Location()) copies; moved(shape.location) would apply the location twice
    return shape.rotate(Axis(tuple(origin), tuple(axis)), deg) if deg else shape.moved(Location())


def assert_click_mesh(name: str, fixed: Shape, moving: Shape, origin, axis, pitch_deg: float,
                      tol: float = 1.0, rel: float = 0.02, min_hit: float = 10.0) -> None:
    """A toothed click joint as exported: in mesh at 0 and one click on (overlap <= `tol` mm^3, or
    `rel` of the half-click overlap if larger -- zero-clearance teeth such as common/face_teeth.py
    leave slivers where the flanks touch), and half a click out collides (> `min_hit` mm^3): the
    positive control that proves the check can see the teeth at all."""
    at = {k: overlap_volume(fixed, rotate_about(moving, origin, axis, k * pitch_deg)) for k in (0.0, 0.5, 1.0)}
    print(f"{name}: overlap {at[0.0]:.2f} mm^3 at 0, {at[1.0]:.2f} one click on ({pitch_deg:g} deg), "
          f"{at[0.5]:.0f} half a click out")
    limit = max(tol, rel * at[0.5])
    assert at[0.0] <= limit and at[1.0] <= limit, (
        f"{name}: teeth overlap {max(at[0.0], at[1.0]):.1f} mm^3 in mesh (limit {limit:.1f}) -- clearance missing")
    assert at[0.5] > min_hit, f"{name}: half a click out does not collide -- the check can't see the teeth"
