## Summary

<!-- One sentence: what changed and why. Then the smallest picture that shows it:
     a render of the part, a before/after file tree, a diff of a workflow step,
     or a call sketch of a helper. Delete the lines you don't use. -->

**Kind:** workflow (framework) / part / assembly / things (real-world object)

```text
<tree, diff or sketch here>
```

## Evidence

<!-- Before and after, from a real run. Renders and screenshots are best
     (./venv/bin/python scripts/render.py <name>); command output is next best
     (the build line that failed and now passes, the hook that refused and now
     accepts). For a fit or load claim, show the number and its source
     (MEASURED / DATASHEET / ASSUMED). -->

- **Before:** <render, failing build line, refused commit, or "new">
  **After:** <render, passing `build_all.py` line, bed-fit line>

- [ ] `./venv/bin/python scripts/build_all.py` passes
- [ ] Guides in `docs/` and the README describe the new workflow -- if what the user sees or does changed
- [ ] Workflow only: no personal files (`PROJECT.md`, `things/`, your parts) -- `upstream.py push` strips them
- [ ] Parts only: layout confirmed by the owner (`CONFIRMED` set in `layout.py`); any new ASSUMED number is in the part header and `things/INVENTORY.md`

## Merge Danger

**Door:** one-way / two-way

<!-- Two-way = revert the commit and nothing is lost. One-way = a printed part,
     a changed `things/` measurement, a renamed command or file people's copies
     already use, or anything a `pull` spreads to every copy of the starter. -->

**Blast Radius:** <one word: part / assembly / every part using this thing / whole workflow>

<!-- What else moves when this merges? E.g. parts that import the changed value,
     parts that must be reprinted, agents' instructions in AGENTS.md or a skill,
     the commit hooks every copy runs. -->
