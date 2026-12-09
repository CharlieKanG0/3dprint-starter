"""Rebuild every part and assembly headless and fail if any assertion breaks.

    ./venv/bin/python scripts/build_all.py            # all parts
    ./venv/bin/python scripts/build_all.py shower_mount
    ./venv/bin/python scripts/build_all.py --staged   # only what the commit touches

A part is any parts/<name>/<name>.py, an assembly any assemblies/<name>/<name>.py
(common/project.py). Parts run first, then assemblies. Each runs in its own process with
PART_CHECK=1, so nothing is exported or sent to a viewer (see common/output.py)
and committed .step files are never rewritten. Run by the pre-commit hook
(.githooks/pre-commit) with --staged, so a change to common/ can't silently break
a part while a half-finished part elsewhere can't block an unrelated commit. A part whose layout.py
is still waiting for the user's letter (CONFIRMED empty) -- and any assembly that loads it -- is listed
as "wait", not failed: it refuses to build by design, and that must not block a fix to the shared code.
A part whose layout.py sets OPEN (what it is waiting on) has that printed beside its result.
"""

import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from common.project import all_scripts, kind_of  # noqa: E402
from common.verify import layout_open, layout_pending  # noqa: E402


def discover(names: list[str]) -> list[Path]:
    scripts = all_scripts()
    if names:
        missing = set(names) - {s.stem for s in scripts}
        if missing:
            sys.exit(f"unknown part(s): {', '.join(sorted(missing))}")
        scripts = [s for s in scripts if s.stem in names]
    return scripts


# Infrastructure changes that can affect every part/assembly unconditionally.
REBUILD_ALL = ("scripts/", "requirements.txt", ".githooks/")


def _module_name(rel_path: str) -> str | None:
    """`common/foo.py` -> `common.foo`, `things/bar.py` -> `things.bar`; None for non-modules."""
    p = Path(rel_path)
    if p.suffix != ".py" or p.stem == "__init__" or len(p.parts) != 2 or p.parts[0] not in ("common", "things"):
        return None
    return f"{p.parts[0]}.{p.stem}"


def _imported_modules(path: Path) -> set[str]:
    """All `common.*` / `things.*` module names imported anywhere in `path` (including inside functions)."""
    tree = ast.parse(path.read_text())
    rel = path.relative_to(ROOT)
    pkg = ".".join(rel.parts[:-1])
    mods: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                mods.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = pkg.split(".")[: max(0, len(pkg.split(".")) - (node.level - 1))]
                base = ".".join([*parts, *([base] if base else [])])
            if base:
                mods.add(base)
                for alias in node.names:
                    if alias.name != "*":
                        mods.add(f"{base}.{alias.name}")
    return mods


def _affected_by_modules(changed_mods: set[str]) -> set[str]:
    """Parts and assemblies that transitively import any module in `changed_mods`."""
    dirty = set(changed_mods)
    lib_files = [
        p for folder in ("common", "things") for p in (ROOT / folder).glob("*.py") if p.stem != "__init__"
    ]
    changed = True
    while changed:
        changed = False
        for p in lib_files:
            mod = f"{p.parent.name}.{p.stem}"
            if mod not in dirty and (_imported_modules(p) & dirty):
                dirty.add(mod)
                changed = True
    return {s.stem for s in discover([]) if _imported_modules(s) & dirty}


def _loaded_parts(script: Path) -> set[str]:
    return set(re.findall(r'\b(?:part|load_part)\(\s*["\']([A-Za-z0-9_]+)["\']', script.read_text()))


def staged_parts(files: list[str] | None = None) -> list[str]:
    """Names to check for the current commit: follows the import graph for `common/*.py` and
    `things/*.py` so leaf modules only rebuild parts that use them (and their assemblies), while
    infrastructure changes rebuild everything. Empty = nothing to check."""
    if files is None:
        files = subprocess.run(
            ["git", "diff", "--cached", "--name-only"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.split()
    # Only scripts git tracks or has staged: a part still being drafted (untracked) is not part of
    # this commit, so it must not fail it (it would, before its design exists).
    indexed = subprocess.run(
        ["git", "ls-files", "--", "parts", "assemblies"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    on_record = {ROOT / f for f in indexed}
    all_scripts_list = [s for s in discover([]) if s in on_record]
    all_names = [s.stem for s in all_scripts_list]

    if any(f.startswith(REBUILD_ALL) for f in files):
        return all_names

    changed_mods: set[str] = set()
    for f in files:
        if f.startswith("common/"):
            mod = _module_name(f)
            if mod is None:
                return all_names
            changed_mods.add(mod)
        elif f.startswith("things/") and f.endswith(".py"):
            mod = _module_name(f)
            if mod is None:
                return all_names
            changed_mods.add(mod)

    try:
        affected = _affected_by_modules(changed_mods) if changed_mods else set()
    except SyntaxError:
        return all_names

    affected |= {f.split("/")[1] for f in files if f.startswith(("parts/", "assemblies/")) and f.count("/") >= 2}
    affected_parts = {s.stem for s in all_scripts_list if kind_of(s) == "parts" and s.stem in affected}
    for s in all_scripts_list:
        if kind_of(s) == "assemblies" and (_loaded_parts(s) & affected_parts):
            affected.add(s.stem)
    return [s.stem for s in all_scripts_list if s.stem in affected]


def _pending_dep(script: Path) -> str | None:
    """First part loaded by an assembly whose layout.py is still waiting for confirmation."""
    for dep in re.findall(r'\b(?:part|load_part)\(\s*["\']([A-Za-z0-9_]+)["\']', script.read_text()):
        if layout_pending(ROOT / "parts" / dep):
            return dep
    return None


def main() -> int:
    env = {**os.environ, "PART_CHECK": "1"}
    failed = []
    args = sys.argv[1:]
    inv = subprocess.run([sys.executable, str(ROOT / "scripts/things.py"), "--check"], capture_output=True, text=True)
    if inv.returncode != 0:  # things/INVENTORY.md is generated; AGENTS.md loads it, so it must be current
        print(inv.stdout.strip())
        return 1
    if args in ([], ["--staged"]):  # the downloaded-model helpers (common/meshmod.py): cheap, and every mod part depends on them
        chk = subprocess.run([sys.executable, str(ROOT / "scripts/check_meshmod.py")], capture_output=True, text=True)
        print(f"{'ok  ' if chk.returncode == 0 else 'FAIL'}  meshmod self-check")
        if chk.returncode != 0:
            print("\n".join(("      " + ln) for ln in (chk.stderr or chk.stdout).strip().splitlines()[-8:]))
            return 1
    if args == ["--staged"]:
        args = staged_parts()
        if not args:
            print("no staged part or shared-code changes; nothing to check")
            return 0
    for script in discover(args):
        open_ = layout_open(script.parent)
        if layout_pending(script.parent):
            why = open_ or "the user's letter (layout not confirmed)"
            print(f"wait  {script.stem}  (waiting on: {why})")
            continue
        if kind_of(script) == "assemblies":
            dep = _pending_dep(script)
            if dep:
                print(f"wait  {script.stem}  (waiting on: {dep}'s layout)")
                continue
        result = subprocess.run(
            [sys.executable, str(script)], env=env, capture_output=True, text=True, timeout=600
        )
        ok = result.returncode == 0
        if not ok and kind_of(script) == "assemblies" and "the layout is not confirmed" in (result.stderr or ""):
            print(f"wait  {script.stem}  (waiting on: a part's layout)")
            continue
        print(f"{'ok  ' if ok else 'FAIL'}  {script.stem}" + (f"  (waiting on: {open_})" if open_ else ""))
        if not ok:
            failed.append(script.stem)
            print("\n".join(("      " + line) for line in (result.stderr or result.stdout).strip().splitlines()[-12:]))
    if failed:
        print(f"\n{len(failed)} part(s) failed: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
