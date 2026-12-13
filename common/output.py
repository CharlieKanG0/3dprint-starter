"""Export + live-view helpers shared by every part script.

Part scripts call `export_part` and `show_part` instead of `export_step` and
`ocp_vscode.show` directly, so one place controls where a model goes:

  (default)       show_part opens the model itself: in Orca, the part's own
                  standalone viewer in a built-in browser tab (started/opened as
                  needed); else the VS Code panel on 3939; else a one-line skip.
                  See common/viewer.py.
  OCP_PORT=3940   push to the viewer on that port instead (scripts/view.py sets it).
  PARAM_<NAME>=x  a sweep override (common/params.py): the viewer still gets
                  the model, but the STEP export is skipped.
  PART_CHECK=1    headless check mode: skip the STEP export and the viewer.
                  Set by scripts/build_all.py (and the pre-commit hook) so a
                  check run never rewrites committed .step files or needs a
                  viewer.
  PART_NO_EXPORT=1  view without exporting: the viewer still gets the model but no
                  .step is written, so a viewing run leaves the tree clean.
                  Set by scripts/view.py.
  PART_RENDER=dir headless render mode: write the STEP into `dir` (not next to
                  the script) and skip the viewer. Set by scripts/render.py;
                  works together with PARAM_* sweeps.
"""

import os
import sys
from pathlib import Path

from build123d import export_step


_LAST_SHOW_OK = False


def check_mode() -> bool:
    return bool(os.environ.get("PART_CHECK"))


def _export_named_step(part, target: Path) -> None:
    """Export `part` to `target` with a clean STEP PRODUCT name (defaulting to `target.stem`)
    so slicers like Bambu Studio show the part name instead of OpenCASCADE's `=>[0:1:1:2]`."""
    had_label = hasattr(part, "label")
    prev_label = getattr(part, "label", "") if had_label else None
    changed = False
    if had_label and not prev_label:
        part.label = target.stem
        changed = True
    try:
        export_step(part, str(target))
    finally:
        if changed:
            part.label = prev_label


def export_part(part, path: str | Path) -> bool:
    """Write `part` to a STEP file. Returns False (and writes nothing) in check mode
    or when any PARAM_* override is set -- a sweep must not overwrite the real model.
    In render mode (PART_RENDER=dir) the file goes to `dir` instead, always."""
    path = Path(path)
    render_dir = os.environ.get("PART_RENDER")
    if render_dir:
        out = Path(render_dir)
        out.mkdir(parents=True, exist_ok=True)
        _export_named_step(part, out / path.name)
        return True
    if check_mode() or os.environ.get("PART_NO_EXPORT") or any(k.startswith("PARAM_") for k in os.environ):
        return False
    _export_named_step(part, path)
    return True


def export_mesh(mesh, path: str | Path) -> bool:
    """`export_part` for a mesh part (a modified downloaded model, common/meshmod.py): writes a
    geometry-only 3MF to `path`. Same modes as `export_part`: nothing in check mode or a PARAM_*
    sweep; in render mode (PART_RENDER=dir) an STL goes to `dir` for scripts/render.py."""
    from common import meshmod

    render_dir = os.environ.get("PART_RENDER")
    if render_dir:
        out = Path(render_dir)
        out.mkdir(parents=True, exist_ok=True)
        meshmod.write_stl(mesh, out / (Path(path).stem + ".stl"))
        return True
    if check_mode() or os.environ.get("PART_NO_EXPORT") or any(k.startswith("PARAM_") for k in os.environ):
        return False
    meshmod.write_3mf(mesh, path, name=Path(path).stem)
    return True


def show_mesh(mesh, ghost=None, name: str | None = None) -> None:
    """`show_part` for a mesh: writes exports/<name>/view.html and opens it in an Orca tab (else the
    default browser). `ghost` = the original model, drawn see-through for comparison. No-op in
    check and render mode. Needs internet (three.js from a CDN); see common/meshview.py."""
    if check_mode() or os.environ.get("PART_RENDER"):
        return
    from common import meshview, printer

    name = name or Path(sys.argv[0]).stem
    url = meshview.open_view(meshview.write_view(mesh, name, ghost=ghost, bed=printer.BED))
    print(f"show_mesh: {name} -> {url}")


def show_part(*objects, name: str | None = None, **kwargs) -> None:
    """Show objects in an OCP viewer -- in Orca, its own built-in browser tab, opened
    automatically (common/viewer.py has the order). No-op in check and render mode;
    skipped with a note, never a blocking prompt, when no viewer can be reached.

    `name` picks the viewer/tab (default: the running script's name). The camera is
    reset on every push so a changed model is never shown through a stale zoom; pass
    reset_camera=Camera.KEEP to keep it."""
    global _LAST_SHOW_OK
    _LAST_SHOW_OK = False
    if check_mode() or os.environ.get("PART_RENDER"):
        return
    from common import viewer

    name = name or Path(sys.argv[0]).stem
    try:
        port = viewer.open_for(name)
    except viewer.ViewerError as e:
        print(f"show_part: {e} -- model not shown")
        return
    if port is None or not viewer.port_open(port):
        print(f"show_part: no OCP viewer running -- model not shown ({viewer.HOWTO})")
        return
    from ocp_vscode import Camera, set_port, show

    if "names" in kwargs and kwargs["names"] is not None:
        # `/` in an ocp_vscode display name splits it into a nested tree group and breaks path lookup.
        kwargs["names"] = [str(n).replace("/", " - ") for n in kwargs["names"]]
    set_port(port)
    kwargs.setdefault("reset_camera", Camera.RESET)
    show(*objects, **kwargs)
    _LAST_SHOW_OK = True
    print(f"show_part: {name} -> http://localhost:{port}/viewer")


def animate_part(
    tracks: list[tuple[str, str, list[float], list]],
    speed: float = 1.0,
) -> None:
    """Attach live Three.js keyframe motion tracks to the preceding `show_part` call.

    Each track is `(object_name, action, times, values)` where:
      - `object_name` matches a `names=[...]` entry from `show_part` (or a full `/Group/...` path).
      - `action` is `"tx"`, `"ty"`, `"tz"`, `"t"`, `"rx"`, `"ry"`, `"rz"`, or `"q"`.
      - `times` is a monotonic list of seconds; `values` has the same length (mm or deg).

    Plays natively inside the OCP viewer with a Play/Pause button and timeline scrubber.
    No-op in check/render mode or when the preceding `show_part` had no active viewer.
    """
    if check_mode() or os.environ.get("PART_RENDER") or not tracks or not _LAST_SHOW_OK:
        return
    from ocp_vscode import Animation

    anim = Animation()
    by_leaf = {p.rsplit("/", 1)[-1]: p for p in anim.paths}
    for obj_name, action, times, values in tracks:
        clean = str(obj_name).replace("/", " - ") if not str(obj_name).startswith("/") else str(obj_name)
        path = clean if clean in anim.paths else by_leaf.get(clean)
        if path is None:
            raise ValueError(f"animate_part: unknown viewer path {obj_name!r}; available: {anim.paths}")
        anim.add_track(path, action, times, values)
    anim.animate(speed=speed)
