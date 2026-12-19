# 3dprint — functional FDM parts, code-first CAD

Parametric functional parts (brackets, clamps, mounts, enclosures) designed
in `build123d` (Python) and FDM-printed. The printer (name, bed size, nozzle)
is described in **`common/printer.py`**; design against those numbers and
read it before checking bed fit. Default materials: PETG, ASA, or their CF
blends. Ask which one if a part's material isn't obvious.

When working in this repo, act as an expert mechanical engineer and Python
software architect: every dimension should be traceable to a reason (a
datasheet, a measured part, a standard), not eyeballed.

**Talk to the user in plain words.** Many people using this repo are not
engineers or programmers. Explain a term the first time you use it (or point
to `docs/glossary.md`), lead with what they'll see and do, and keep code,
file paths and commands out of the conversation unless they ask.

**First session:** if `PROJECT.md` still contains `<!-- not filled in yet -->`,
start by onboarding the user before anything else, in a few short questions:
their printer model (then set `common/printer.py` -- bed size, height,
nozzle -- from the maker's specs), the materials they use, what they like to
make and what it attaches to, which coding agent and editor they use (e.g.
Claude Code, Antigravity, Codex, or Cursor -- inside Orca, Terminal, or VS
Code; it decides where sketches and models open), which slicer they use
(finished files are opened in it), whether they have calipers, whether
to back their work up to a private GitHub repo (`upstream.py private`), and
-- only if SolidCraft is installed -- whether new parts should be built in it
(`- **Default shape route:** solidcraft` in `PROJECT.md`; default build123d). Write
the answers into `PROJECT.md`, remove the marker, and carry on with whatever
they asked. The user-facing guides are in `docs/` (`getting-started.md`,
`designing.md`, `modifying.md`, `glossary.md`, `sharing.md`).

**Session context:** read `PROJECT.md` (who this copy belongs to and what they
build -- printer, materials, the thing their parts attach to, their editor)
and `things/INVENTORY.md` (what real-world objects are on file and what is
still unmeasured) before doing anything. Agents that support `@` file imports
also load them automatically below:

@PROJECT.md

The real objects this copy's parts fit -- a roof platform, a rail, recovery
boards, a handset -- live in `things/<name>.py`, one module each, every number
tagged MEASURED / DATASHEET / GIVEN / ASSUMED. The generated inventory of what
is on file and what is still unmeasured:

@things/INVENTORY.md

- **When a part fits something already on file, use it:** import the numbers
  from `things/` (never retype them, so a corrected measurement reaches every
  part) and don't ask for what is there; say if a value you rely on is
  ASSUMED. Unrelated parts can ignore `things/`.
- **When the user describes a new real object that future parts are likely to
  fit** (a rack, a rail, a board -- not a one-off measurement), **offer once**
  to save it to `things/`: fold the question into ones you are already asking,
  or into the final report. If they say yes, `scripts/new.py thing <name>`,
  tag every number with its source and date, save their photos as
  `things/photos/<name>_*.jpg`, and run `scripts/things.py --write`
  (`build_all` fails while the inventory is stale).
- Parts-specific design choices stay in the part; `things/` holds only facts
  about the real object.

## The one rule: sketch first

A request to design or change a part starts with questions and a layout
sketch, **never with geometry**. The first reply reads the photos, says what
is known and what is assumed, and draws lettered candidate layouts (step 0
below). The part script refuses to build until `layout.py` records the user's
choice (`require_layout` in `common/verify.py`), so skipping the sketch only
produces an error. The `design-part` skill (`.agents/skills/design-part/`)
walks the whole loop.

## Workflow

0. **Sketch before you model.** Draw the assembly as a labelled 2D schematic
   with `common/sketch.py`: `./venv/bin/python scripts/new.py part <name>`
   creates `parts/<name>/layout.py` (and the part script), draw what exists,
   the part and the hardware at true positions, add dimensions, state each
   number's source (measured / datasheet / assumed) in `notes()`, and run it
   to get `layout.svg`. Look at it yourself before showing the user (macOS:
   `qlmanage -t -s 1200 -o <dir> layout.svg` writes a PNG you can read; or
   open it in the browser and screenshot it) and fix overlapping labels; add a
   side view when heights matter. Draw each candidate layout as its own
   lettered schematic. The user confirms by letter plus corrections; "yes" to
   an either/or is not a confirmation. Then, and only then, set `CONFIRMED` in
   `layout.py` to their letter, corrections and the date. Given a product link
   or model name, read it yourself before asking for anything: the spec table
   and every gallery photo (a browser tool if you have one, else fetch the
   HTML and download the images, else search for the maker's datasheet). Ask
   the user only for what none of those give, say what you tried, and source
   each number in `notes()` (datasheet / retailer spec / measured). Reference
   photos settle orientation, so read the installed-state photo before the
   first line of geometry. When an earlier part did the same job, record in
   `EARLIER` (`layout.py`) what each of its features was for, kept or dropped;
   the part won't build while it is empty. Likewise `MOVES`: each motion the
   part must give, at least two places it could happen (where it mounts; a
   fastener already there), and which candidate uses which -- candidates differ
   in structure, not only in how a joint locks. A new mechanism mid-design (a different joint,
   lock, or way to fold) goes back to this step: sketch lettered options,
   don't just code one.
1. Fill in `parts/<name>/<name>.py` (from `parts/templates/part_template.py`,
   created by `scripts/new.py` above).
2. Name every dimension as a parameter at the top of the script. No magic
   numbers in the geometry body — if a number appears twice, it belongs in
   the parameters section.
3. Build the part, add the assertions described below, then run it:
   ```
   ./venv/bin/python parts/<name>/<name>.py
   ```
   This exports `<name>.step` next to the script and shows the model in an
   OCP viewer by itself -- an Orca built-in browser tab, the VS Code panel,
   or your default browser (`common/viewer.py`, `docs/viewer.md`). **Finish
   every design step with a plain run** (not `PART_CHECK`), so the user sees
   the finished model without asking; screenshot it and check it before you
   report.
4. Render the first build (`./venv/bin/python scripts/render.py <name>` ->
   PNGs in `exports/`; read them) and compare it to the reference photos
   before refining. A wrong shape caught here costs one build; caught after
   the details are in, it costs all of them.
5. When files go to the slicer for a real print, mark them as the part's next
   version: `./venv/bin/python scripts/printed.py <name> "<material, which pieces>"`
   (a tag, `<name>/v1`, on the committed files; `backup` keeps it). Once a part has
   been printed and test-fit, move its backlog line from "Backlog" to "Done" in
   `parts/BACKLOG.md`.

### Modifying a downloaded model

A `.3mf` / `.stl` the user downloaded (MakerWorld, Printables...) is a **mesh**, not a CAD solid:
follow the `modify-model` skill (`.agents/skills/modify-model/`), which carries the whole loop and
its rules; `docs/modifying.md` is the user's guide. Sketch-first and `CONFIRMED` apply as for any
part, and the output is a geometry-only `.3mf`: the user's slicer profile, never the creator's.

### Improving the workflow

Treat this workflow as a product. Watch for friction the whole time, not only
when asked: a wrong build, a slow feedback loop, something the user had to
explain twice. Make a small fix that is clearly in scope as you go; end a part
task by proposing one concrete fix for anything bigger: a helper in `common/`,
a check in `scripts/`, a template, or a doc. Confirm before anything that
touches the user's settings or other projects.

When a change alters what the user sees or does (a new step, a renamed
command, a new folder), update the guides in `docs/` and the README in the
same commit, so they never describe an old workflow.

Keep every fix generic, so it serves any future part and not just the one at
hand:
- Workflow steps point at templates and helpers, never at one part's files;
  a part's own files are at most a worked example.
- No part-specific names, roles or dimensions inside `common/` helpers.
- Before calling a new helper done, try it on an unrelated shape (a helper
  written for a bracket should also draw or build a tube clamp).

**Lessons live in the repo, not in agent memory.** When the user corrects how
you work and the lesson would apply to any part, write it here, in the skill,
or as a helper or check -- as a framework commit -- not only in your private
memory. Memory stays on one machine; the repo reaches every copy. Personal
facts (their printer, vehicle, editor) go in `PROJECT.md`.

### Framework vs. your project

This repo is (a copy of) the shared starter,
https://github.com/CharlieKanG0/3dprint-starter. The **framework** -- `common/`,
`scripts/`, the templates, `docs/`, `AGENTS.md` (with `CLAUDE.md` symlink),
`.agents/skills/` (with `.claude/skills` symlink), the worked example; the
exact list is in `scripts/upstream.py` -- is the workflow everyone shares.
Your parts and assemblies, `PROJECT.md`, `common/printer.py` and
`parts/BACKLOG.md` are **yours**: they go to the owner's private repo, never
to the starter. A file of your own inside a shared folder (a helper for your
own hardware in `common/`, say) is listed in `.upstream-private` so it stays
yours too.

- Never mix the two in one commit: a workflow fix is its own commit, a part
  is its own commit. The pre-commit hook refuses a mixed commit
  (`upstream.py check-commit`); if one slips past it, `scripts/upstream.py push`
  shares only its framework files and leaves yours here.
- **Two remotes.** `origin` is the owner's **private** repo and takes
  everything; `upstream` is the public starter and takes only framework
  commits, as a pull request. With no `origin` yet, the work exists on one
  computer: offer `upstream.py private` once.
- **The loop: branch -> your main -> `backup` -> `push` (pull request) ->
  owner merges -> `release` -> `pull` -> `backup`** (diagram in `docs/sharing.md`). Merge a finished branch (a part or a
  fix) into main and run `upstream.py backup` straight away: it is private,
  so back up without asking. `push` shares only what is on main, as a pull
  request on the starter (one `share` branch, updated on each push), never
  straight to its main. Its description follows `.github/pull_request_template.md`
  (Summary, Evidence, Merge Danger): `push` fills in the commits, you fill in the
  before/after evidence from real runs and the merge danger (`gh pr edit`). The owner
  merges it on GitHub (merge commit or rebase, not squash), then `pull` brings it back.
  Each pull request is the starter's next version (v1, v2...): `push` writes its entry
  in `CHANGELOG.md`, and `release` makes it a GitHub release once merged.
- Personal facts (your printer, material, vehicle, editor) go in `PROJECT.md`
  or `common/printer.py`, never into framework files.
- `./venv/bin/python scripts/upstream.py status` shows workflow commits not
  yet shared, starter updates not yet merged, and what isn't backed up;
  `pull` merges the starter's updates; `push` opens or updates the pull
  request (ask the owner first -- it is a public repo). A `pre-push` hook
  blocks any push of your own files to the starter, whatever the remote is
  called; `backup` refuses a repo GitHub says is public.

### Environment

`./setup.sh` does everything (uv-managed Python 3.12 venv in `./venv`, the
standalone viewer in `./.viewer-venv`, F3D, the git hook) and is safe to
re-run. If an import fails, re-run it before debugging anything else.

**Do not add `cadquery` to this venv.** It and `build123d` pin incompatible
versions of the underlying `OCP` binding (`cadquery` wants `cadquery-ocp` in
`[7.9.3.1, 8.0)`, `build123d` wants `cadquery-ocp-novtk` in `[8.0, 8.1)`) —
installing both corrupts the shared `OCP` namespace and produces confusing,
unrelated-looking import errors. If a task genuinely needs cadquery, use a
separate venv.

### Viewing and checking

- Viewer (VS Code panel or a browser tab): `docs/viewer.md`.
- `./venv/bin/python scripts/build_all.py` rebuilds every part and assembly
  headless and fails on a broken assertion. `.githooks/pre-commit` runs it with `--staged`:
  only the parts a commit touches, following the import graph for `common/*.py`
  and `things/*.py` (leaf modules only rebuild parts that import them;
  infrastructure changes rebuild everything; `./setup.sh` enables it).
- Several parts together (a bracket on its rail, a box and its lid): write an assembly, `assemblies/<name>/<name>.py` from
  `assemblies/templates/assembly_template.py` (`common/assembly.py`). It
  places the parts with reference geometry and asserts overlaps, contact and
  clearances; `view.py`, `render.py` and `build_all.py` take its name like a
  part's. Add one as soon as a part has to fit something else -- see
  `docs/viewer.md`; `common/assembly.py`'s docstring has a complete example.
- **A part whose shape is a SolidCraft design** (`scripts/new.py part <name>` when `PROJECT.md`'s
  "Default shape route" is solidcraft, or `--solidcraft` for one part; `--build123d` overrides;
  README "How the two routes differ", `docs/designing.md#designing-in-solidcraft`): `parts/<name>/<name>.sc` is the
  source, built and edited via SolidCraft (`solidcraft-cli`, its live MCP server, or by hand).
  The part script (`parts/templates/solidcraft_part_template.py`) re-exports every body headless with
  `common/solidcraft.py` (`export_bodies`, `load_design`, `design_params`), checks each one, and
  writes `<name>_<Body>.step/.3mf`, so `build_all`, `render`, `view` and `asm.part(name,
  step=f"{name}_{Body}")` work unchanged. Sketch-first and `CONFIRMED` still apply. Model bodies in
  assembled position, set each print face (`body.print_face`), mark guesses ASSUMED in the
  parameter comment (the part prints them), and read sizes in assemblies from `design_params`,
  never retype them. Every number the design shares with `things/` or `common/hardware.py` goes in
  the part script's `SHARED` dict (`assert_params`), since the design can't import them.
  `PARAM_<sc param>="<expr>"` sweeps it like any part. Default to the hybrid flow in
  `.agents/skills/design-part/solidcraft.md` (read it before the first SolidCraft call): build,
  check and export headless with the CLI first (`solidcraft-cli run <steps.json> --save
  parts/<name>/<name>.sc`), open the `.sc` in SolidCraft to inspect, then use live MCP in the same
  session for face-click or in-place iteration (or run a watched live build over MCP when the owner
  asks to watch; the app must be open with agents allowed before the first MCP call). Still finish
  with a plain run of the part script so the checked result opens in the viewer.
- A design from another CAD app arrives as files: one STEP per printed piece in assembled position,
  one 3MF per piece laid on its print face. Check it with an assembly that loads them via
  `common/external.py` (`load_step`, `check_print_file`, `rotate_about` for joint positions,
  `assert_click_mesh` for toothed joints) against `things/`; change the design in that app and
  re-export, never patch the files here.
- `PARAM_<NAME>=x ./venv/bin/python parts/<name>/<name>.py` sweeps a
  parameter declared with `param()` (`common/params.py`); sweeps never
  overwrite the `.step`.

## House rules

- **Two goals shape every part: organic form and strength for its weight.** The load path decides
  the outline, so one shape serves both. *Organic*: walls taper from where the load is held to where
  it arrives, sections flow into each other through large blends (5+ mm where there is room) or
  lofts, outlines are arcs and splines, every curve oriented to print without supports; flats and
  sharp corners stay where something mates, seals, clicks or sits on the bed. `PROJECT.md` names the
  owner's preferred style. *Strength for weight*: put material where `common/strength.py` says the
  stress is and take it out elsewhere (tapers, arches, ribs, windows, hollow sections); double-sided
  support before thicker walls. Finish by reporting grams (`weigh`) beside the lowest safety factor;
  `check_safety` marks a section past 3x the needed factor "overbuilt": slim it, or say what it is
  sized by instead (a fit, a print minimum, stiffness).
- **Never fuse faces that coincide, and chamfer before adding bosses.** A boss
  fused onto a plate with the *same radius* as the plate's rounded end (two
  cylinder walls on one surface) gives an **invalid** solid: it still shows one
  solid and a plausible volume, but its STEP re-imports as empty shells, so an
  assembly "passes" every check against nothing. Make the boss a fraction
  smaller (1 mm ledge), and chamfer the bed-facing outline on the plate alone
  *before* stacking the boss on it (a boss extruded from the bed face splits
  the outline into coincident arcs and the chamfer fails). `assert_single_solid`
  now checks `is_valid` and `load_part` refuses a STEP with no solid.
- **Build cutting tools outside an open `BuildPart` block if you'll
  `.locate()` them before subtracting.** Constructing a primitive (e.g.
  `Cylinder(...)`) as a bare statement *inside* an open `with BuildPart()`
  context auto-adds it to the part at its *unlocated* position first,
  because the add happens at construction time, before any chained
  `.locate()` call. This silently fuses a stray blob into the part — it
  will not raise an error, and may not even be visible until you check
  volume or bounding box. Build the tool standalone above the `BuildPart`
  block, locate it there, then subtract it inside the block instead.
- **Verify hole/feature placement with the true OCC axis, never
  `Face.center()`.** `Face.center()` on a cylindrical face is only the axis
  for a full 360° revolution; for a partial or trimmed face (a slot's end
  cap) it can be off by exactly the radius, which looks plausible in review.
  `common/verify.py`'s `assert_holes` / `cylinder_axes` query the real axis.
- **Reuse `common/hardware.py` and `common/tolerances.py`** for bolt
  counterbores, heat-set insert holes, and clearance fits rather than
  retyping dimensions per part. If a part needs a size that isn't in those
  tables yet, add it there, not inline.
- **Chamfer bed-facing perimeter edges** (3mm, 45° is a reasonable default)
  on any part with a flat base against the print bed — it breaks the sharp
  corner that catches and lifts during printing, especially relevant for
  ASA/ASA-CF given their higher warp tendency vs. PETG.
- **Engraving on gently curved walls: cut from a flat backstop plane, not a
  B-spline `offset()` core.** Subtracting a curved B-spline offset core from
  extruded font glyphs or multi-stroke logos can produce a solid that passes
  in-memory checks but drops solids on STEP re-import. Extrude the 2D graphic
  outward from a clean flat chord/secant plane positioned one deboss depth
  behind the wall for uniform depth and valid planar pocket floors.
- **Insert and counterbore dimensions are starting points, not
  guarantees.** Heat-set insert hole sizing varies meaningfully by brand and
  length; confirm against the actual insert's datasheet before cutting a
  part you intend to actually use, and update `common/hardware.py` with
  what you measure works.

## Print/material notes (PETG / ASA / CF blends)

These are ballpark starting points to design against, not measured
tolerances for your specific printer/filament combo — validate empirically
and fold corrections back into `common/tolerances.py` rather than into one
part's script.

- Minimum wall thickness: ≥1.2mm for a cosmetic/light-duty single wall,
  ≥2mm where the wall is actually load-bearing.
- Avoid unsupported overhangs steeper than ~45° from vertical; ASA/ASA-CF
  tolerate bridging and steep overhangs worse than PETG, so prefer
  reorienting or adding a chamfer/fillet lead-in over relying on supports
  for a part meant to be reprintable without manual cleanup.
- Holes print slightly undersized on FDM; if a dowel/pin/shaft needs a
  verified slip fit, test-print the hole and adjust via
  `common/tolerances.py`'s `FIT` table rather than hardcoding a one-off
  compensation in the part.
- Vertical-wall engraving / text: keep horizontal strokes level (`0°`) —
  shallow angles (`< 15°`) stair-step harshly at 0.2 mm layer heights — and
  use stroke widths ≥ 1.0–1.2 mm (≥ 2.5× nozzle width) at 0.6–0.8 mm depth so
  lines print crisp and support-free.
- ASA-CF and PETG-CF are both more brittle and more dimensionally stable
  than their unfilled counterparts — prefer them for parts that need flat,
  accurate mating faces (brackets, clamp bases); prefer unfilled ASA/PETG
  where some flex or impact resistance matters more than stiffness.

## Verify before calling a part done

Every part script starts with `require_layout(__file__)` and ends with the
checks in `common/verify.py`: `assert_single_solid` (one solid that OCC calls
valid: catches the stray-blob bug above and broken booleans), `assert_bbox`, `assert_volume`, `assert_holes` (true axes), and
`bed_fit(...)` printed so the print orientation is on record. Prefer
extending that module over writing a check inline in one part.

A part that carries load (a phone stand, an arm, a clamp jaw) also names its load cases and checks
them with `common/strength.py` (`bending_stress` / `strip_stress` + `check_safety`): say which way
the stress runs relative to the print layers -- across them is the weak direction -- and keep the
default 4x safety factor. "Looks too thin" from the user is answered with these numbers, then a fix.

Parts that move (hinges, sliders, clips) check their fit in the script at
every limit of travel -- each click position, the stops, stowed -- and
include a positive control that proves the check can see a collision (e.g.
half a click out of mesh must overlap). `common/face_teeth.py` builds
spring-loaded click joints.

## Parts backlog

Flat list at `parts/BACKLOG.md`, not a ticket tracker: most work here is a
single bounded part (parametrize, build, verify, print). Add an idea as a
line, move it to "Done" once printed and fit-checked. A part left part-way
says what it is waiting on (the user's letter, a measurement, a test print)
in two places, kept current: `OPEN` in its `layout.py` (build_all prints it)
and "Waiting on:" in its backlog line. Picking a part back up starts there.

## Worked example

`parts/shower_mount/` shows the whole loop on a real multi-part mechanism:
`layout.py` with the lettered sketches and the `CONFIRMED` record, then
`shower_mount.py` -- named parameters with sources, `ASSUMED` values listed
in the header, a toothed click hinge (`common/face_teeth.py`), a telescopic
arm, eight supportless prints, and fit checks for every moving part. Copy its
patterns; don't build on it. The owner may delete it.
