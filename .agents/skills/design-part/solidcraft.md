# Building a part in SolidCraft (hybrid CLI + live MCP)

Read before the first SolidCraft call of a session. It is this repo's working
notes on top of SolidCraft's own guide (`solidcraft-cli skill solidcraft-modeling`
or `skill_reference`) and its MCP docs (github.com/tangency-labs/solidcraft,
`docs/mcp.md`).

The default workflow is **hybrid**: build, check and export headless with
`solidcraft-cli` first, open the `.sc` in SolidCraft to inspect, then use live
MCP in the same agent session for face-click or in-place iteration. CLI-first
gives the lowest token cost, a reproducible recipe, and uses zero live app
connections (SolidCraft caps concurrent live MCP connections, so keeping new
geometry and full rebuilds headless avoids exhausting slots). Live watched
builds over MCP remain available whenever the owner explicitly asks to watch.

## Default path: CLI-first build, check & open

Use this for new geometry and full rebuilds:

1. **Read the guide once, narrowly.** `solidcraft-cli skill solidcraft-modeling`
   (or `skill_reference {"skill": "solidcraft-modeling", "file": "SKILL.md"}`)
   for the workflow; the ~15k-token `reference.md` only when a command shape
   below and `solidcraft-cli commands` / `find_commands` don't settle it.
2. **Work the numbers in Python, not in prose.** Heights, clearances at every
   joint position and the expected volume of each stage go in `layout.py` (or
   a scratch script) and are printed. Reasoning a whole part through in
   thinking is slow, invisible to the owner, and gets redone when the shape
   changes.
3. **Run the recipe headless and check it.** Write the command list as JSON
   (e.g. under `exports/`), build the design, verify it, and check visuals
   before opening the app:
   - Build and save:
     `solidcraft-cli run <steps.json> --save parts/<name>/<name>.sc`
     (add `--results` or `--param-check warn` when debugging a step).
   - Measure and verify timeline health:
     `solidcraft-cli eval parts/<name>/<name>.sc`
   - Visual check without the GUI:
     `solidcraft-cli snapshot parts/<name>/<name>.sc --out <shot.png> --view iso`
     (supports `--section`, `--body`, `--no-grid`).
   - Finish each body with `body.print_face`, then run the part script
     (`./venv/bin/python parts/<name>/<name>.py`): its checks and viewer are
     the record.
4. **Open in SolidCraft to inspect.** Open the saved file in the desktop app
   (macOS: `open -a SolidCraft parts/<name>/<name>.sc`) so the owner can orbit
   it, inspect sections, or click faces for the next iteration.

## Live MCP in the same session (face-click iteration & watched builds)

Once the `.sc` is open, stay in the current agent session over live MCP (rather
than switching to an uncontexted chat) when the owner clicks faces or asks for
in-place tweaks, or when the owner explicitly asks to watch a build live. Open
SolidCraft with Preferences > Assistant > "Let AI agents connect" on **before**
the first MCP call of a session, or the call connects to a hidden headless copy.

1. **Target the design.** Open the part's `.sc` in its own tab with a
   `call_command` of its own (rollback batches refuse tab changes):
   `doc.open {"path": "<absolute path>.sc", "new_tab": true}`. From then on pass
   `"document": "<absolute path>.sc"` on every `batch` and `call_command`: the
   default is whatever tab is in front, and the owner switches tabs while you
   work. Done when `doc.open` names the design you expect.
2. **Inspect cheaply.** To see what a design holds, call
   `inspect_design {"measure": false, "sketches": false, "timeline": "summary"}`
   (or `"bodies": "names"`), only after step 1, so it reads your design. Hole
   and boss axes: `body_topology {"body": ..., "faces": "cylinders"}`. Totals:
   `measure {"summary": true}`.
3. **Iterate in place.** Change parameters with `parameters.change` and update
   features with `timeline.redefine` (or `timeline.reorder` / `timeline.roll_to`):
   never rebuild from scratch on screen -- rebuilding from the start in the
   window looks like going in circles and wastes tokens.
4. **If the owner asks for a watched live build:** first run the whole step
   list and the fit and strength checks headless on a copy
   (`solidcraft-cli run steps.json --save <copy>.sc`), then build once cleanly
   in the window in stages:
   - **Block out first:** every body as plain primitives (box, cylinder) at
     true size and position plus parameters in that first batch, so the owner
     sees the whole part within minutes. Details (holes, pockets, teeth,
     chamfers) follow as one stage each, then the shape pass (AGENTS.md
     "House rules": organic form, strength for weight).
   - **Check each stage in one `batch`** with `"verbose": false` and an
     `"expect": {"volume_mm3": ..., "bodies": ..., "bbox": ...}` from Python:
     the reply then carries the check, with no separate `measure`. Run a risky
     boolean (face teeth, a fillet or shell on a busy body) first with
     `"dry_run": true`. A stage is done when `expectation.ok` is true; a
     mismatch means fix that feature (`timeline.redefine`) before the next stage.
5. **Save and verify.** Finish each body with `body.print_face`, save (`save`
   as a batch step, `document` set), then run the part script: its checks and
   viewer are the record, not SolidCraft's replies.

## Command shapes used in this repo (checked 2026-12-09)

- Primitives with expressions: `solid.box {length, width, height, center:
  [x, "expr", "expr"], body_name, operation, targets}`; `solid.cylinder
  {radius|diameter, height, base, axis: "X"|"Y"|"Z", operation, targets}`;
  `solid.cone {radius, top_radius, height, base, operation, targets}`. Always
  give `operation`; `body_name` names the body, `name` the feature.
- Hex pocket: sketch, `sketch.polygon.circumscribed {"center": [x, y],
  "radius": "af/2 + press", "sides": 6}`, then `sketch.constraint.horizontal
  {"line": "l1"}` (dof 0 when centred on the sketch origin; off the origin add
  `sketch.dimension {"entities": ["origin", "c1.center"], "type": "vertical",
  "value": "expr"}` and `sketch.constraint.vertical {"points": ["origin",
  "c1.center"]}`), `sketch.finish`, `solid.extrude {"sketch": ..., "distance":
  ..., "operation": "cut"}`.
- Edit a feature: `timeline.redefine {"feature": name, "command": id,
  "params": {...}}`; move it: `timeline.reorder {"feature": name, "position":
  index}`.
- Copies and joins: `solid.move {bodies, axis, angle, origin, translate,
  copy}`; `solid.combine {target, tools, operation: join|cut|intersect}`.
- Tabs: `document.list`, `document.activate {document_id}`.
- A long or reusable step list: a JSON file run with `batch {"path": ...}`.
  `timeline.export_script {"path": ...}` writes the design as such a file.

## Traps met here

- `batch {"path"}` reads only folders the agent may use: this repo, so put step files in `exports/`.
- Edge and face picks (`edges: [[x,y,z]]`) take plain numbers; an expression is refused.
- A `join` placed after a hole is cut fills the hole back in: order it before
  the cut (`timeline.reorder`), or cut again.
- An `execute` batch step is `{"command": "execute", "params": {"command":
  id, "params": {...}}}`; a plain command id as the step is simpler.
- The app's save can drop print faces (0.58: `body.print_faces` says set, the
  saved file has none, so the 3MF check fails "not on the bed"). Give the part
  script the points: `export_bodies(SC, print_faces={body: (x, y, z)})`.
- Bare angle numbers are degrees in modelling commands, radians in camera
  settings.
- `screenshot`, `documents`, `check_parameters` and `version` may be missing
  from a client's tool list: use `document.list`, `inspect.parameter_variants`
  through `call_command`, and the part script's viewer or `scripts/render.py`
  to see the model.

- Setting many parameters costs ~50 tokens of reply each, `verbose` or not: add only the new ones,
  and change only those whose value changed. A rebuild for a new layout reuses the rest.
- Fillet a root or spline edge before the cuts and teeth land on it: `timeline.roll_to {"feature":
  ...}`, fillet, `timeline.roll_to_end`. The error names the largest radius that builds.
- A shape trimmed by a revolved "bell" (a fork, a pedestal): model blocky, then `solid.combine`
  `intersect` with the revolve. One spline profile sets the form; `sketch.move_points` reshapes it.

## Settings that cut every reply (owner's machine, once)

- SolidCraft: Preferences > AI > Agents through MCP > **Compact output**:
  JSON replies stop being pretty-printed and `inspect_design` summarises
  sketches. Or add `--compact` to the server's `args`.
- Open SolidCraft with "Let AI agents connect" on **before** starting the
  agent session, so the server bridges to the window from the first call.
