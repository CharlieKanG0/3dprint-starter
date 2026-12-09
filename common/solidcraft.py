"""SolidCraft designs as parts: the saved .sc file is the source, the repo re-exports and checks it.

SolidCraft (a parametric CAD app with an agent interface) is optional: only parts made from a .sc
file need it, through its command-line tool `solidcraft-cli` (headless -- the app need not be open).
A SolidCraft part looks like any other part to the rest of the repo:

    parts/<name>/
        layout.py           sketch first, CONFIRMED, as for every part
        <name>.sc           the design: edit it in SolidCraft (by hand, its Assistant, or an agent over MCP)
        <name>.py           thin script (parts/templates/solidcraft_part_template.py): re-exports every
                            body from the .sc, checks it, writes <name>_<Body>.step / .3mf

    from common.solidcraft import design_params, load_design

    bodies = load_design(SC)                 # {"Base": Shape, ...}: fresh from the .sc, one valid solid each
    p = design_params(SC)                    # {"grip_d": Param(value=23.0, unit="mm", comment="ASSUMED ..."), ...}
    p["Zt"].value                            # read sizes from the design instead of retyping them
    assert_params(SC, {"slot_y": CHANNEL_SPACING / 2})   # numbers typed into the design match things/

PARAM_<NAME>=<expr> environment variables become SolidCraft parameter overrides (`--param`), so
`PARAM_grip_d="24 mm" ./venv/bin/python parts/<name>/<name>.py` sweeps the design without touching
the .sc. Exports are cached under exports/.solidcraft_cache keyed on the .sc bytes + overrides.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from common.project import ROOT

CLI = "solidcraft-cli"
CACHE = ROOT / "exports" / ".solidcraft_cache"


@dataclass(frozen=True)
class Param:
    value: float  # base units: mm for lengths, radians for angles, plain number otherwise
    unit: str
    expression: str
    comment: str

    @property
    def assumed(self) -> bool:
        return "ASSUMED" in self.comment.upper()


def available() -> bool:
    return shutil.which(CLI) is not None


def _cli(*args: str) -> subprocess.CompletedProcess:
    if not available():
        raise RuntimeError(f"{CLI} not found: install SolidCraft (it ships the CLI) to build parts made from a .sc file")
    run = subprocess.run([CLI, *args], capture_output=True, text=True, cwd=ROOT)
    if run.returncode != 0:
        tail = "\n".join((run.stderr or run.stdout).strip().splitlines()[-12:])
        raise RuntimeError(f"{CLI} {args[0]} failed:\n{tail}")
    return run


def overrides() -> dict[str, str]:
    """PARAM_<NAME>=<expr> from the environment, as SolidCraft parameter overrides."""
    return {k[len("PARAM_"):]: v for k, v in sorted(os.environ.items()) if k.startswith("PARAM_")}


def _resolved(sc: Path, params: dict[str, str]) -> tuple[Path, Path]:
    """(design file with the overrides applied, its cache folder)."""
    key = hashlib.sha1(sc.read_bytes() + json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]
    out = CACHE / sc.stem / key
    out.mkdir(parents=True, exist_ok=True)
    if not params:
        return sc, out
    design = out / sc.name
    if not design.exists():
        _cli("run", str(sc), *[a for k, v in params.items() for a in ("--param", f"{k}={v}")],
             "--save", str(design), "--quiet")
    return design, out


def evaluate(sc, params: dict[str, str] | None = None) -> dict:
    """SolidCraft's own measurement of the design: bodies (name, volume, bbox...), params, timeline.
    Fails if any timeline feature fails."""
    sc = Path(sc)
    design, out = _resolved(sc, overrides() if params is None else params)
    report = out / "eval.json"
    if not report.exists():
        _cli("eval", str(design), "--quiet", "--json-out", str(report))
    return json.loads(report.read_text())


def design_params(sc, params: dict[str, str] | None = None) -> dict[str, Param]:
    """Every user parameter of the design, evaluated (overrides applied)."""
    return {p["name"]: Param(float(p["value"]), p.get("unit") or "", p.get("expression") or "", p.get("comment") or "")
            for p in evaluate(sc, params)["params"]}


def export_bodies(sc, params: dict[str, str] | None = None,
                  print_faces: dict[str, tuple[float, float, float]] | None = None) -> dict[str, tuple[Path, Path]]:
    """Each body of the design as (<body>.step in its modelled position, <body>.3mf laid on its print
    face), written to the cache. A body with no print face set is written as it lies (the 3MF check
    then fails unless it already sits flat).

    `print_faces` {body: a point (mm) on the flat face to lay it on} sets the face for the export only,
    overriding the design's. Needed when the app's own save drops them (SolidCraft 0.58, 2026-12-10)."""
    sc = Path(sc)
    params = overrides() if params is None else params
    design, out = _resolved(sc, params)
    files = {}
    for body in [b["name"] for b in evaluate(sc, params)["bodies"]]:
        face = (print_faces or {}).get(body)
        tag = "_" + hashlib.sha1(json.dumps(face).encode()).hexdigest()[:8] if face else ""
        step, mesh = out / f"{body}.step", out / f"{body}{tag}.3mf"
        if not step.exists():
            _cli("exec", "--in", str(design), "file.export", json.dumps({"path": str(step), "bodies": [body]}))
        if not mesh.exists() and face:
            script = out / f"{body}{tag}.json"
            script.write_text(json.dumps([
                {"command": "body.print_face", "params": {"body": body, "point": list(face)}},
                {"command": "file.export", "params": {"path": str(mesh), "bodies": [body], "lay_on_print_faces": True}}]))
            _cli("run", str(script), "--in", str(design), "--quiet")
        elif not mesh.exists():
            _cli("exec", "--in", str(design), "file.export",
                 json.dumps({"path": str(mesh), "bodies": [body], "lay_on_print_faces": True}))
        files[body] = (step, mesh)
    unknown = set(print_faces or {}) - set(files)
    assert not unknown, f"{sc.name}: print_faces names no such body: {', '.join(sorted(unknown))}"
    return files


def load_design(sc, params: dict[str, str] | None = None) -> dict:
    """{body name: build123d solid} fresh from the .sc, each checked to be one valid solid
    (common/external.load_step), in the design's modelled (assembled) position."""
    from common.external import load_step

    return {body: load_step(step) for body, (step, _) in export_bodies(sc, params).items()}


def report_assumed(sc, params: dict[str, str] | None = None) -> list[str]:
    """Print and return the design's parameters whose comment says ASSUMED."""
    out = [f"{n} = {p.expression} ({p.comment})" for n, p in design_params(sc, params).items() if p.assumed]
    for line in out:
        print(f"{Path(sc).stem}: ASSUMED {line}")
    return out


def assert_params(sc, expected: dict[str, float], tol: float = 0.01, params: dict[str, str] | None = None) -> None:
    """The design's parameters agree with the repo's numbers (values in mm / radians / plain numbers).

    A build123d part imports its numbers from things/ and common/hardware.py; a SolidCraft design
    can't, so they are typed into its parameters and can drift. Assert the ones that matter, e.g.
    `assert_params(SC, {"slot_y": CHANNEL_SPACING / 2})`: a new caliper reading in things/ then fails
    here until the design's parameter is changed to match (in SolidCraft, or headless with
    `solidcraft-cli run <sc> --param "slot_y=12.6 mm" --save <sc>`)."""
    have = design_params(sc, params)
    bad = []
    for name, want in expected.items():
        assert name in have, f"{Path(sc).name}: no parameter {name!r} (has: {', '.join(sorted(have)[:12])}...)"
        if abs(have[name].value - want) > tol:
            bad.append(f"  {name} = {have[name].value:g} in the design, {want:g} in the repo")
    assert not bad, f"{Path(sc).name}: parameters out of step with things/ / hardware:\n" + "\n".join(bad)
    print(f"{Path(sc).stem}: {len(expected)} parameters match the repo's numbers ({', '.join(expected)})")
