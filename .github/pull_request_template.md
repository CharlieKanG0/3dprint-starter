## Summary

<!-- One sentence: what changed and why. Then the smallest picture that shows it:
     a render of the part, a before/after file tree, or a call sketch of a helper.
     Delete the lines you don't use. -->

**Kind:** part / assembly / things (real-world object) / workflow (framework)

```text
<tree, diff or sketch here>
```

## Evidence

<!-- Before and after. Renders and screenshots are best (./venv/bin/python scripts/render.py <name>);
     build output is next best. For a fit or load claim, show the number and its source
     (MEASURED / DATASHEET / ASSUMED). -->

- **Before:** <render, failing build line, or "new part">
  **After:** <render, passing `build_all.py` line, bed-fit line>

- [ ] `./venv/bin/python scripts/build_all.py` passes
- [ ] Layout confirmed by Charlie (`CONFIRMED` set in `layout.py`) -- parts only
- [ ] Any new ASSUMED number is listed in the part header and `things/INVENTORY.md`

## Merge Danger

**Door:** one-way / two-way

<!-- Two-way = revert the commit and nothing is lost. One-way = a printed part,
     a changed `things/` measurement, a renamed command, or anything already
     pushed to the public starter. -->

**Blast Radius:** <one word: part / assembly / every part using this thing / whole workflow>

<!-- What else moves when this merges? E.g. parts that import the changed `things/` value,
     parts that must be reprinted, guides in `docs/` that now describe the old workflow,
     a framework commit that mixes in your own files. -->
