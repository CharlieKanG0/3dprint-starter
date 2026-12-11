# Building a part in SolidCraft over MCP

Read before the first SolidCraft call of a session. It is this repo's working
notes on top of SolidCraft's own guide (`skill_reference`) and its MCP docs
(github.com/tangency-labs/solidcraft, `docs/mcp.md`): how to build a part the
owner can watch, at the lowest token cost. Every SolidCraft reply is paid for in
tokens, so the leading word here is *staged*: plan one stage, build it, check
it with numbers, show it.

## Steps

1. **Target the design.** Open the part's `.sc` in its own tab with a
   `call_command` of its own (rollback batches refuse tab changes):
   `doc.open {"path": "<absolute path>.sc", "new_tab": true}`. From then on pass
   `"document": "<absolute path>.sc"` on every `batch` and `call_command`: the
   default is whatever tab is in front, and the owner switches tabs while you
   work. Done when `doc.open` names the design you expect.
2. **Read the guide once, narrowly.** `skill_reference {"skill":
   "solidcraft-modeling", "file": "SKILL.md"}` for the workflow; the
   ~15k-token `reference.md` only when a command shape below and
   `find_commands` don't settle it. To see what a design holds:
   `inspect_design {"measure": false, "sketches": false, "timeline": "summary"}`
   (or `"bodies": "names"`), only after step 1, so it reads your design.
3. **Work the numbers in Python, not in prose.** Heights, clearances at every
   joint position and the expected volume of each stage go in `layout.py` (or
   a scratch script) and are printed. Reasoning a whole part through in
   thinking is slow, invisible to the owner, and gets redone when the shape
   changes.
4. **Block out first.** The first build stage is every body as plain
   primitives (box, cylinder) at true size and position, so the owner sees
   the whole part within minutes. Parameters go in that same first batch.
   Details (holes, pockets, teeth, chamfers) follow as one stage each, then the
   shape pass (AGENTS.md "House rules": organic form, strength for weight).
5. **Build each stage in one `batch`** with `"verbose": false` and an
   `"expect": {"volume_mm3": ..., "bodies": ..., "bbox": ...}` from step 3: the
   reply then carries the check, with no separate `measure`. Run a risky
   boolean (face teeth, a fillet or shell on a busy body) first with
   `"dry_run": true`. A stage is done when `expectation.ok` is true; a
   mismatch means fix that feature (`timeline.redefine`) before the next stage.
6. **Check positions cheaply.** Hole and boss axes: `body_topology {"body":
   ..., "faces": "cylinders"}`. Totals: `measure {"summary": true}`.
   When the owner wants to watch, first run the whole step list and the fit and strength checks headless on a copy
   (`solidcraft-cli run steps.json --save <copy>.sc`), then build once in the window. After that, change the model in
   place (`parameters.change`, `timeline.redefine`): rebuilding from the start on screen looks like going in circles.
7. **Finish** each body with `body.print_face`, save (`save` as a batch step,
   `document` set), then run the part script: its checks and viewer are the
   record, not SolidCraft's replies.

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
