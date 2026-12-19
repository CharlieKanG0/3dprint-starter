---
name: design-part
description: Use whenever the user asks to design, make, model, or change a physical part, mount, bracket, holder, clamp, enclosure, or assembly for 3D printing in this repo -- including follow-ups that add a mechanism ("make it fold", "make it telescopic") -- before writing any geometry.
---

# Design a part: sketch first, then model

(Starting from a model the user **downloaded** -- a `.3mf` / `.stl`? Use the `modify-model` skill instead.)

Follow `AGENTS.md` "Workflow". This is the order, with the steps people skip in bold.

1. **Read every photo first.** On a feature branch, check first whether `main`
   or `origin/main` already has newer `things/` measurements (`git fetch origin`
   when offline/stale, then `git log --oneline HEAD..origin/main -- things/`).
   Always inspect every photo in `things/photos/<thing>_*` rather than trusting
   prose labels alone, and verify that sub-dimensions sum to the measured outer
   envelope before sketching. The installed-state photo settles orientation
   (record it as `DOWN` in `layout.py`, so sketches and renders show it in use).
   Say what you can see and what you can't. **Open every product link or model
   name yourself** -- spec table, every gallery photo, the maker's datasheet --
   before asking the user for a single dimension. When newly delivered hardware
   is measured later, record its photos and caliper readings in `things/` first,
   then check whether the real numbers simplify or strengthen the part.
2. **Ask before drawing.** Name the facts you need (what it holds, where it
   mounts, measurements, how it's used, materials, hardware) in one short
   list. Separate `ASSUMED` values into **mating/structural blockers** (mounting
   rail or slat width, bolt spacing, clamping profile -- where a wrong guess
   forces a full redesign) vs. **tunable clearances** (one-parameter tweaks). If
   any mating blocker is still `ASSUMED` in `things/INVENTORY.md`, tell the user
   which 2-3 caliper measurements prevent rework. If they still say "assume
   the rest", assume -- write every assumed number into the sketch notes and
   the part header as ASSUMED, and keep the first model simple and parametric
   (skip ornate detailing and companion parts until real measurements or a
   test-fit confirm the interface).
   For anything that adjusts, ask **how it is used** in this first round: how
   often it is adjusted (each use, once a trip), by hand or with a tool, and
   while moving or only when parked. These decide where each motion can live.
   A guess that sets the part's size (a load factor, a speed, how far a pole
   is extended) is a question for the user, not an assumption: name it and its
   effect ("bumps at 5x weight nearly triple the size") before adding parts to meet it.
3. **Sketch lettered candidates.** `./venv/bin/python scripts/new.py part <name>`
   creates `parts/<name>/layout.py`. Draw what exists, then each candidate
   layout as its own lettered schematic (A, B, C) at true scale, dimensions
   with sources in `notes()`, using the exact `common/sketch.py` roles
   (`"existing"`, `"feature"`, `"part"`, `"cutout"`, `"hardware"`, `"carried"`,
   `"guide"` -- never draw printed holes or drains in red `"hardware"`).
   **Before drawing, map the motions** in `MOVES` (`layout.py`): each way the
   part must move or adjust, and for each at least two places it could happen
   -- one where the part meets what it mounts on (a base that turns on its own
   bolts, a clamp that slides along its rail), one using a fastener or part that
   is there anyway. Ask of every existing part: can it do a second job?
   Before finalizing candidates, check:
   - **Different by structure:** candidates differ in where the motions happen and how many parts
     there are, not only in how a joint locks (teeth vs. pin vs. friction is one candidate drawn three
     ways). Include the fewest-parts candidate, with jobs merged into parts that are there anyway.
   - **Earlier versions:** read every part on file that did this job -- geometry, checks and backlog
     notes -- and record in `EARLIER` (`layout.py`) what each feature was *for*, kept or dropped + why.
     Show the user the dropped ones beside the sketch. "Fresh design" frees the shape; the lessons carry over.
     The earlier part's lessons carry over, its structure does not: don't start the candidates from it.
   - **Bed face:** keep large flat parts flush on `Z = 0` (never add small
     underside lugs that float the whole base onto supports).
   - **Drains:** for outdoor recessed pockets, verify every drain hole opens
     into free air, not onto a solid mounting surface.
   - **Material & stiffness:** for flexible unfilled filaments (PETG/ASA), check
     unused Z headroom under carried objects for tapered ribs/arches ($h^3$
     stiffness) or a continuous bottom shear web for twist resistance and bed
     adhesion.
   - **Organic form, strength for weight** (AGENTS.md "House rules"): draw the outline along the load
     path -- tapered, arched, blended -- so the owner picks a shape and not a stack of boxes.
   Run `layout.py`.
4. **Look at the sketch yourself** (macOS: `qlmanage -t -s 1200 -o <dir> layout.svg`,
   then read the PNG). Fix overlapping labels and anything wrong. Open it for
   the user (in Orca: `orca tab create --url file://<abs path>/layout.svg`).
5. **Recommend one, then wait.** The user answers with a letter plus
   corrections. "Yes" to an either/or is not an answer -- ask which.
   **Rejected as too big, heavy or busy?** Before sketching again, list what
   each feature adds (grams, mm) and what it is for; cut what causes the bulk
   and keep the rest. Removing a whole motion or a sound structure (a fork, a
   second support) along with it is a choice to show the user, not a default.
6. **Record it:** set `CONFIRMED = "<letter> + <corrections> -- user, <date>"`
   in `layout.py`. Never before they answer.
7. **Model it** in the route `new.py` picked (PROJECT.md "Default shape route",
   else build123d; it prints which). build123d: fill in the copied
   `parts/templates/part_template.py`. SolidCraft: follow the hybrid flow in
   `solidcraft.md` (this folder) -- build, check and export the `.sc` headless
   via `solidcraft-cli` first, open the `.sc` in SolidCraft to inspect, then
   use live MCP in the same session for face-click or in-place iteration (or a
   watched live build when asked) -- with bodies in assembled position, named,
   print faces set, guesses noted ASSUMED, every number shared with
   `things/`/hardware in the part script's `SHARED`, then run the part script
   (AGENTS.md "Viewing and checking"). Either way: every dimension a named parameter, ISO hardware from
   `common/hardware.py`, fits from `common/tolerances.py`, winding-safe profile
   extrusions (`extrude_x` / `extrude_y` / `extrude_z`) from `common/shapes.py`,
   fit checks for anything that moves, and `common/strength.py` load checks
   (along vs. across print layers) for any load-bearing part. Before exporting:
   - **Print-direction audit:** check every side-protruding sub-feature (bayonet
     ears, hooks, latches, pawls) in bed orientation so it lies flush on `Z = 0`
     or transitions at `<= 45°`, and assert minimum `Z ≈ 0` bed contact area on
     small flat-printed parts so floating sub-features never slip past `min.Z == 0`.
   - **Shape pass:** once the mechanism checks pass on blocks, do one pass on form (taper, blend, hollow,
     arch each body), then re-run every check. Done when each remaining sharp edge, flat slab and "overbuilt"
     line has a reason.
   - **Vibration retention:** on a vehicle or outdoors, name what still holds if each
     knob, thread or clamp shakes loose (a second clamp, a hard stop, a keeper, a
     safety cord). For quick-release pins and latches, check that retention
     (snap-click detent, hard stop, or keeper) alongside static load strength, and assert a positive mid-travel detent overlap plus
     hard-stop collision beyond travel limits.
   - **Bed-facing overhangs:** start bed-facing transitions (`Z = 0`) on knobs,
     caps, and domes with a **straight `<= 40-45°` ruled bevel** -- never a
     near-tangent `ruled=False` curve that curls without supports. Save smooth
     organic curves for vertical or inward-tapering upward faces.
   - **Captive nut pockets:** default hex pockets in knobs/handles to **press-fit
     retention** (`+0.06 mm` flat guide + 3x `0.12-0.14 mm` crush ribs on
     alternating flats + `0.4 mm` 45° lead-in), size depth `~0.05 mm` shallower
     than the measured nut so it bears flush metal-to-metal on the washer, and
     assert a positive crush-rib bite control against the measured nut.
   - **Anti-slip teeth & hard stops:** for sliding shear locks, use **deep
     (`>= 2.0 mm`) steep-flank (`<= 12°`) trapezoidal spline teeth** backed by a
     rigid wall (`>= 4.5 mm`) rather than shallow 45° V-grooves; extend
     through-hole centering collars down to kiss the mating rail/base (`0.05 mm`
     nominal gap) so bolt clamping loads a solid hard stop instead of flexing the
     cap across an air gap.
   - **Enclosed-channel support cleanout:** when a closed-end captive channel
     needs internal support, add a small `Ø4-5 mm` teardrop-topped push-out hole
     through the closed end (smaller than the captive bolt head) so an Allen key
     pushes the support core straight out the open keyhole.
   - **Engraving on mirrored L/R parts:** always deboss text/logos **per-hand
     after mirroring** so left and right parts both read left-to-right.
   When a part uses reusable store-bought hardware (clamping knobs, locking pins,
   latches, straps), save it once in `things/<name>.py` with a `build_*()`
   clearance solid rather than duplicating its dimensions across parts and assemblies.
8. **Show it:** finish with a plain run of the part script -- the model opens
   in the viewer by itself (an Orca tab, VS Code, or the browser). When a design
   has **multiple moving parts**, attach live keyframe tracks via `animate_part(...)`
   (`common/output.py`, backed by `ocp_vscode.Animation`) so the user can play
   and scrub the assembly motion right inside the 3D viewer at zero extra token
   cost. Verify the **active** Orca viewer tab actually rendered the model
   (`orca screenshot --json`, without a stale `--page` ID) rather than assuming
   a printed URL means the browser WebSocket received it, and avoid putting
   clickable `http://localhost:<port>/viewer` links in chat replies (opening a
   fresh tab shows only the blank default logo). Compare with the photos, and
   render (`scripts/render.py <name>`) on a first build.
9. **Report**: what was built, its weight in grams and lowest safety factor, what the checks cover, every ASSUMED value,
   hardware to buy, what to print first to test (a short slice through a fitting
   feature: `export_mesh(meshmod.test_piece(part, ...))`), concrete print
   settings tuned for the chosen material (wall loops, fast 3D infill like
   `Cubic` vs. slow `Gyroid`, bed adhesion / aux-fan notes for long parts, the
   exact Z-rotation angle whenever `bed_fit.angle_deg != 0` -- checking
   `BED_DUAL_NOZZLE` too if defined in `common/printer.py`, and if the part has
   shallow `<= 1 mm` vertical-wall debossing, note upfront that the slicer may
   flag a harmless "floating cantilever / enable supports" alert so the user
   leaves Supports OFF) -- and, if the user described a new real object future
   parts will likely fit, offer to save it to `things/` (AGENTS.md), unless you
   already asked.
   When a PETG part uses a dual-nozzle **PLA breakaway support**, always specify:
   **Support/raft base = Default (PETG)** and **Support/raft interface = PLA**
   (`2` top & `2` bottom interface layers, `0 mm` top/bottom Z-distance, `0 mm`
   interface spacing, `0.35 mm` XY distance) -- never PLA on the hot PETG build
   plate -- with bed temp `<= 70 °C`, slight chamber venting, and multi-part
   plates split to separate objects (**Split -> To Objects**) so supports are
   enabled **per-object only** on parts that truly need them. When the user
   saves a `.3mf` project and asks to verify settings, run
   `./venv/bin/python scripts/check_3mf.py <path-or-part>` to inspect its
   slicer settings, part counts, filament slots, placed bed fit, and common
   support/temperature traps directly rather than guessing.
   **Hand it to their slicer:** always ask the user first, naming the exact
   file(s) to load. Once confirmed, open the `.step` in the slicer `PROJECT.md`
   names, in a **new project/window** every time -- never imported into a
   project they already have open (macOS: `open -n -a "<Slicer>" <file>`; plain
   `open -a` adds it to the open project) -- and show it in the file browser
   (`open -R <file>`), so they never hunt for a path. Not named yet? Ask once
   and write it into `PROJECT.md`. When they say they're printing it, commit
   the part and mark it: `scripts/printed.py <name> "<material, which pieces>"`.

A new mechanism halfway through (a different joint, a lock, a way to fold)
goes back to step 3 with lettered options for it.

Worked example of the whole loop: `parts/shower_mount/` (`layout.py`, then
`shower_mount.py`).
