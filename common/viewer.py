"""Find or start an OCP viewer for a part and show it in a built-in browser tab.

Shared by `common/output.show_part` (every part/assembly run) and `scripts/view.py`.

Where a model goes when a script runs (first match wins):
  1. OCP_PORT set           -> that viewer (scripts/view.py sets it after preparing the tab).
  2. Inside Orca            -> the part's own standalone viewer (stable port from 3940,
                               remembered in exports/viewers.json), started if needed,
                               shown in an Orca built-in browser tab (opened, or switched to).
  3. VS Code panel on 3939  -> there.
  4. Viewer venv installed  -> the part's own standalone viewer in your default browser
                               (opened once per viewer process; VIEW_REOPEN=1 reopens).
  5. none of the above      -> skipped with a one-line note (never blocks on a prompt).
"""

from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import webbrowser
from pathlib import Path

from common.project import ROOT

EXPORTS = ROOT / "exports"
REGISTRY = EXPORTS / "viewers.json"
BASE_PORT = 3940
VSCODE_PORT = 3939
HOWTO = "run ./setup.sh for the browser viewer, see docs/viewer.md"


def viewer_python() -> str:
    """Interpreter with ocp_viewer: OCP_VIEWER_PYTHON, else ./.viewer-venv (setup.sh), else ~/.venvs/ocpviewer."""
    if os.environ.get("OCP_VIEWER_PYTHON"):
        return os.environ["OCP_VIEWER_PYTHON"]
    for cand in (ROOT / ".viewer-venv/bin/python", Path.home() / ".venvs/ocpviewer/bin/python"):
        if cand.exists():
            return str(cand)
    return str(ROOT / ".viewer-venv/bin/python")


class ViewerError(RuntimeError):
    pass


def port_open(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def in_orca() -> bool:
    """Running inside the Orca IDE, with its CLI available to open browser tabs."""
    return bool(os.environ.get("ORCA_WORKTREE_ID")) and shutil.which("orca") is not None


def load() -> dict[str, int]:
    return json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {}


def assign(name: str, reg: dict[str, int] | None = None) -> int:
    """Stable port for `name` (first free one from BASE_PORT), remembered in exports/viewers.json."""
    reg = load() if reg is None else reg
    if name not in reg:
        port = BASE_PORT
        while port in reg.values() or port_open(port):  # skip ports taken by other parts or other viewers
            port += 1
        reg[name] = port
        EXPORTS.mkdir(exist_ok=True)
        REGISTRY.write_text(json.dumps(reg, indent=2))
    return reg[name]


def ensure_viewer(port: int) -> bool:
    if port_open(port):
        return False
    py = viewer_python()
    if not Path(py).exists():
        raise ViewerError(f"viewer interpreter not found: {py} -- run ./setup.sh")
    EXPORTS.mkdir(exist_ok=True)
    log = open(EXPORTS / f"viewer_{port}.log", "w")
    subprocess.Popen(
        [py, "-m", "ocp_viewer", "--port", str(port), "--axes0", "--grid_xy"],
        stdout=log, stderr=log, start_new_session=True,
    )
    for _ in range(60):
        if port_open(port):
            return True
        time.sleep(0.25)
    raise ViewerError(f"viewer on port {port} did not start; see exports/viewer_{port}.log")


def _orca_json(*args: str) -> dict:
    out = subprocess.run(["orca", *args, "--json"], capture_output=True, text=True)
    return json.loads(out.stdout)["result"] if out.returncode == 0 and out.stdout else {}


def _client_endpoints(port: int) -> set[str]:
    """Remote `host:port` endpoints currently connected to the viewer on `port`."""
    try:
        out = subprocess.run(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:ESTABLISHED"],
            capture_output=True, text=True, timeout=2.0,
        )
    except (OSError, subprocess.SubprocessError):
        return set()
    marker = f":{port}->"
    endpoints: set[str] = set()
    for line in out.stdout.splitlines()[1:]:
        idx = line.find(marker)
        if idx != -1:
            endpoints.add(line[idx + len(marker):].split()[0])
    return endpoints


def _has_client(port: int) -> bool:
    """True if at least one TCP client has an established connection to `port`."""
    return bool(_client_endpoints(port))


def ensure_tab(port: int, reload: bool = False) -> str:
    """Show the viewer's tab: an Orca built-in tab (switched to, or created), else the default
    browser (once per viewer process; VIEW_REOPEN=1 reopens). Returns the URL.

    A push to a viewer with no tab connected is lost, and duplicate tabs for the same port can
    steal ocp_viewer's active WebSocket handle. In Orca, duplicate tabs for `url` are closed and
    a newly created, unloaded, disconnected, or deduplicated tab is reloaded and waited on until
    a fresh client socket connects before the caller pushes."""
    url = f"http://localhost:{port}/viewer"
    if not shutil.which("orca"):
        if os.environ.get("VIEW_REOPEN") is None and _seen(port):
            print(f"viewer tab: {url}  (closed it? re-run with VIEW_REOPEN=1)")
            return url
        print(f"opening {url}")
        webbrowser.open(url)
        time.sleep(3.0)
        return url
    matches = [t for t in _orca_json("tab", "list").get("tabs", []) if t.get("url") == url]
    deduped = False
    if len(matches) > 1:
        tab = next((t for t in matches if t.get("active")), matches[0])
        for dup in matches:
            if dup["browserPageId"] != tab["browserPageId"]:
                _orca_json("tab", "close", "--page", dup["browserPageId"])
        deduped = True
    else:
        tab = matches[0] if matches else None

    before = _client_endpoints(port)
    if tab:
        page_id = tab["browserPageId"]
        _orca_json("tab", "switch", "--page", page_id)
        need_reload = reload or deduped or not tab.get("loaded", True) or not before
        if not need_reload:
            return url
        if not _orca_json("reload", "--page", page_id):
            _orca_json("goto", "--page", page_id, "--url", url)
    else:
        _orca_json("tab", "create", "--url", url)

    for _ in range(25):
        now = _client_endpoints(port)
        if now - before:
            time.sleep(0.5)
            return url
        time.sleep(0.2)
    if _has_client(port):
        time.sleep(0.5)
    return url


def _seen(port: int) -> bool:
    """True if this viewer process already had a browser tab opened by an earlier run."""
    marker = EXPORTS / f"viewer_{port}.opened"
    pid = ",".join(map(str, pids(port)))
    if marker.exists() and marker.read_text() == pid:
        return True
    EXPORTS.mkdir(exist_ok=True)
    marker.write_text(pid)
    return False


def open_for(name: str) -> int | None:
    """Port to push `name` to, with its viewer up and (in Orca) its tab showing; None if no viewer."""
    if os.environ.get("OCP_PORT"):
        return int(os.environ["OCP_PORT"])
    if in_orca():
        port = assign(name)
        started = ensure_viewer(port)
        ensure_tab(port, reload=started)
        return port
    if port_open(VSCODE_PORT):
        return VSCODE_PORT
    if Path(viewer_python()).exists():
        port = assign(name)
        started = ensure_viewer(port)
        ensure_tab(port, reload=started)
        return port
    return None


def pids(port: int) -> list[int]:
    out = subprocess.run(["lsof", "-tiTCP:%d" % port, "-sTCP:LISTEN"], capture_output=True, text=True).stdout
    return [int(p) for p in out.split()]
