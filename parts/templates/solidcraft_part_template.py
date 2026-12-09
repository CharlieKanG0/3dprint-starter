"""<Part name> -- <one-line purpose>.  Geometry: <part_name>.sc (SolidCraft).

<Longer description: what it mounts to or mates with, and what it's for.>

The design lives in <part_name>.sc and is edited in SolidCraft -- by hand, by its Assistant, or by
an agent over its MCP server. This script never changes it: it re-exports every body from the .sc
(headless, `solidcraft-cli`), checks each one, and writes <part_name>_<Body>.step / .3mf next to
itself, so build_all, render, view and assemblies treat it like any other part (common/solidcraft.py).

Layout:    layout.py -> layout*.svg, confirmed before modelling (AGENTS.md step 0)
SolidCraft: give each printed body a name and a print face (body.print_face) before saving;
           model it in its assembled position against the thing it fits (e.g. slat top at Z = 0);
           mark guessed parameters with "ASSUMED" in the parameter's comment.
Material:  <ASA / ASA-CF / PETG-CF -- which and why>
Run:       ../../venv/bin/python <part_name>.py
           PARAM_<sc parameter>="<expr>" ../../venv/bin/python <part_name>.py   (try a value; writes nothing)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # repo root, for `common`

from common.external import check_print_file
from common.output import export_mesh, export_part, show_part
from common.solidcraft import assert_params, design_params, export_bodies, report_assumed
from common.verify import assert_bbox, assert_volume, bed_fit, require_layout  # noqa: F401
from common.external import load_step

# No geometry before the user has confirmed a layout (AGENTS.md step 0).
require_layout(__file__)

HERE = Path(__file__).resolve().parent
SC = HERE / "<part_name>.sc"

# ---------------------------------------------------------------------------
# The bodies, fresh from the design. Expected numbers: write them once you know them, so an edit in
# SolidCraft that breaks a body fails here, not on the printer.
# ---------------------------------------------------------------------------
EXPECTED = {
    # "Base": {"bbox": (220.0, 50.0, 36.3), "volume": (160_000, 180_000)},
}

# Numbers the design must share with the repo. A build123d part imports these; a SolidCraft design has
# them typed into its parameters, so check every one it uses (things/, common/hardware.py, tolerances):
#   from things.<thing> import SLOT_SPACING
#   assert_params(SC, {"slot_y": SLOT_SPACING / 2, "bolt_clear": 6.6})
# A new caliper reading in things/ then fails the build until the design is updated to match.
SHARED = {}

# If the app's save loses the print faces (the 3MF check says a body is "not on the bed"), name a point
# on each body's bed face here: export_bodies(SC, print_faces={"Base": (50, 0, 0)})
files = export_bodies(SC)
assert files, f"{SC.name} has no bodies yet -- model it in SolidCraft and save"
p = design_params(SC)  # read sizes from the design: p["name"].value (mm / radians)
report_assumed(SC)
if SHARED:
    assert_params(SC, SHARED)

bodies = {}
for body, (step, mesh_file) in files.items():
    solid = load_step(step)
    if body in EXPECTED:
        want = EXPECTED[body]
        assert_bbox(solid, want["bbox"], tol=0.1, on_bed=False)
        assert_volume(solid, *want["volume"])
    mesh = check_print_file(mesh_file)
    export_part(solid, HERE / f"<part_name>_{body}.step")
    export_mesh(mesh, HERE / f"<part_name>_{body}.3mf")
    bodies[body] = solid

# Strength (common/strength.py) and fit against things/ (an assembly) go here or in
# assemblies/<part_name>/ -- see AGENTS.md "Verify before calling a part done".

show_part(*bodies.values(), name="<part_name>")
