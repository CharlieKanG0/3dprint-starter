# Changelog

Each version is one batch of workflow changes merged into the starter, newest first.
`scripts/upstream.py push` writes the entry into its pull request; once that is merged,
`scripts/upstream.py release` marks the version on GitHub.

## v4 -- 2026-12-19

- make SolidCraft CLI-first + in-session live MCP hybrid flow the default

## v3 -- 2026-12-13

- add scripts/check_3mf.py slicer pre-flight check & clean STEP part names

## v2 -- 2026-12-12

- FDM bed-bevel, press-fit nut, deep spline, cleanout & PETG+PLA support rules

## v1 -- 2026-12-12

- part scripts can set SolidCraft print faces at export, since the app's save can drop them
- a redesign lists what the old part did; assemblies notice changed SolidCraft designs
- every part aims for organic form and strength for its weight; strength checks flag overbuilt sections and weigh parts
- volumes are integrated to a tolerance, since the default reads ~10% off on spline outlines; SolidCraft shape-pass notes
- the organic-form rule asks for support-free curves and points at the owner's style
- SolidCraft builds the owner watches are tested headless on a copy first, then built once and edited in place
- sketches start from a map of the motions -- where each could happen, incl. where the part mounts -- and candidates differ in structure
- versions -- the starter gets a numbered CHANGELOG.md entry per pull request and a GitHub release once merged; printed parts get <part>/vN tags
