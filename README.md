# 3dprint-starter

**Design your own 3D-printable parts by describing them to an AI.** You say
what you need ("a mount for my shower head on the roof rack, height
adjustable, folds away"), share a few photos and measurements, and your
coding agent designs it with you: it asks questions, draws options for you to
pick from, builds a 3D model you can spin around, checks that it will fit and
print, and hands you a file to send to your printer.

No CAD software and no coding needed. You make the decisions; the agent does
the drawing, the maths and the checking. Works with **Claude Code**,
**Antigravity**, **Codex**, **Cursor**, or any `AGENTS.md`-compatible coding
agent.

<p align="center">
  <img src="docs/images/shower_mount_sketch.png" width="49%" alt="Three lettered design options drawn by the agent for a lock">
  <img src="docs/images/shower_mount_3d.png" width="49%" alt="The finished shower mount as a 3D model in the viewer">
</p>
<p align="center"><em>Left: the agent sketches options A, B and C for you to choose from.
Right: the finished design, a folding shower-head arm, in the 3D viewer.</em></p>

## What you need

- **A Mac** (Linux works too).
- **A coding agent** such as [Claude Code](https://claude.com/claude-code),
  Antigravity (`agy`), [Codex](https://openai.com/codex), or Cursor. We
  recommend running it inside the **Orca** app, which shows the agent, your
  sketches and the 3D model side by side. Plain Terminal and VS Code work too.
- **A 3D printer** and its slicer (Bambu Studio, OrcaSlicer, PrusaSlicer...).
- **Digital calipers** help a lot (about $20). Good measurements make parts that fit first time.

## Get started (about 10 minutes)

Open Terminal, paste this, and press Enter:

```sh
git clone https://github.com/CharlieKanG0/3dprint-starter.git ~/3dprint && cd ~/3dprint && ./setup.sh
```

Then open the `3dprint` folder in your coding agent and say hello. The agent
will ask a few questions about your printer and what you like to make, and set
itself up. **[Getting started](docs/getting-started.md)** walks through every
step, including setting up your agent and printing your first part.

## How designing works

1. **You describe what you need.** Photos of where it goes, measurements if
   you have them, and anything that matters ("must fold flat", "PETG").
2. **The agent asks questions** about anything it can't see or look up. If you
   send a product link, it reads the specs itself.
3. **The agent sketches options**, labelled A, B, C, and recommends one. You
   reply with a letter, plus any changes ("B, but make the arm longer").
   Nothing gets modelled until you've picked.
4. **The agent builds the 3D model.** It opens in a viewer you can spin,
   zoom, and (for moving parts) play as an interactive 3D motion animation.
   Behind the scenes it checks the part is solid, fits your printer's bed, and
   that moving pieces don't collide.
5. **You print it,** starting with the small critical piece to test the fit.
6. **Tell the agent how it fit** ("the clip is about 1 mm loose"). It adjusts
   the design, and remembers the correction for your future parts.

More on each step, with tips: **[Designing a part](docs/designing.md)**.

**Already have a model you downloaded** (a `.3mf` from MakerWorld, say) and want
to change it: lighter, faster to print, or with a hole or clamp added? The agent
checks the file, tells you where the plastic goes, and edits it the same
sketch-first way: **[Changing a model you downloaded](docs/modifying.md)**.

## The whole workflow at a glance

Every part goes through the same steps. The only fork is **how its 3D shape
is made**: a Python script the agent writes (the default) or a design in the
optional SolidCraft app. You only ever decide; the agent draws, builds and
checks.

```mermaid
flowchart TD
    subgraph S1["1 · Describe (same for both routes)"]
        A["You: what it's for, where it goes,<br/>photos, product links"] --> B["Agent reads PROJECT.md + things/<br/>(your saved measurements)<br/>and opens product links itself"]
        B --> C["Agent asks only for what's missing<br/>and lists what it has to ASSUME"]
    end
    subgraph S2["2 · Sketch first (same)"]
        C --> D["Agent draws lettered options A, B, C<br/>layout.py → layout_*.svg, opened in a tab"]
        D --> E{"You reply: a letter + changes"}
        E --> F["Recorded as CONFIRMED in layout.py<br/>(nothing builds without it)"]
    end
    F --> R{"Shape route?<br/>PROJECT.md default,<br/>or asked for this part"}
    subgraph PY["3a · Python route (build123d)"]
        P1["Agent writes parts/name/name.py<br/>every size a named parameter;<br/>numbers imported from things/ + hardware tables"] --> P2["Agent runs it"]
        P2 --> P3["You see the part only now:<br/>the finished model opens in the 3D viewer tab"]
    end
    subgraph SC["3b · SolidCraft route"]
        Q1["new.py part name --solidcraft<br/>layout.py + empty name.sc + checking script"] --> Q2["Model built in the SolidCraft window,<br/>you watch it appear step by step:<br/>agent over MCP, SolidCraft's Assistant, or you"]
        Q2 --> Q3["Each piece: modelled where it sits assembled,<br/>named, print face set;<br/>guessed sizes noted ASSUMED"]
        Q3 --> Q4["Save name.sc (the single source)"]
        Q4 --> Q5["Agent runs name.py: re-exports every piece<br/>without opening the app (solidcraft-cli),<br/>checks the design's numbers match things/"]
        Q5 --> Q6["The checked pieces open in the 3D viewer tab too"]
    end
    R -->|build123d| P1
    R -->|solidcraft| Q1
    subgraph S4["4 · Checks (same)"]
        K1["Part: one valid solid, size + volume, holes,<br/>fits the bed; print files lie flat"] --> K2["Assembly vs things/: bolts in slots, gaps,<br/>every joint position + a collision self-test,<br/>strength at 4x (along / across layers)"]
    end
    P3 --> K1
    Q6 --> K1
    K2 --> V["Pictures + report: ASSUMED values,<br/>hardware to buy, print settings, test piece"]
    V --> W{"You look. Change something?"}
    W -->|"Python: say it in words"| P1
    W -->|"SolidCraft: click a face in the app<br/>and say what, or change it yourself"| Q2
    W -->|"looks right"| X["Agent asks, then opens the test piece<br/>in your slicer (a new window)"]
    X --> Y["You print the test piece, then the part"]
    Y --> Z{"How did it fit?"}
    Z -->|"a new measurement → things/<br/>a fit correction → tolerances"| B
    Z -->|"fits"| DONE["Backlog → Done; saved to git, backed up;<br/>toolbox fixes offered to the shared starter"]
```

### Optional: designing in SolidCraft

SolidCraft is a parametric CAD app with an AI interface. Choose it if you'd
rather see the model being built, nudge it by hand, or click a face and say
"make this thicker". Set it as your default with one line in `PROJECT.md`
(`- **Default shape route:** solidcraft`), or ask for it on a single part.
The design file is the source: the repo never edits it, only re-exports and
checks it.

```mermaid
sequenceDiagram
    actor You
    participant Agent as Coding agent<br/>(Claude Code...)
    participant App as SolidCraft app<br/>(you watch)
    participant CLI as solidcraft-cli<br/>(no window)
    participant Repo as This folder

    You->>Agent: "design a mount for ..."
    Agent->>You: options A, B, C (layout.py)
    You->>Agent: "B, but taller"
    Agent->>Repo: new.py part name (empty name.sc)
    Agent->>App: builds the model over MCP<br/>(or you, or its Assistant)
    App-->>You: the model appears live
    App->>Repo: saves parts/name/name.sc
    Agent->>CLI: name.py: re-export every piece
    CLI->>Repo: name_Piece.step + name_Piece.3mf
    Agent->>Repo: checks: solid, size, bed, numbers vs things/,<br/>fit + joints + strength (assembly)
    Agent->>You: results + 3D viewer tab
    You->>App: click a face: "make this thicker"
    App->>Repo: save, and the checks run again
```

**How the two routes differ**

| | Python (build123d) | SolidCraft |
| --- | --- | --- |
| Where the shape lives | `parts/name/name.py` | `parts/name/name.sc` (plus a short checking script) |
| Who builds it | the agent writes code | the agent drives the app, SolidCraft's Assistant, or you |
| When you see it | after each build: the finished part opens in the 3D viewer tab | live in the SolidCraft window while it's built, then in the viewer tab after the checks |
| Pointing at something | describe it, or a screenshot | click a face in SolidCraft; the agent gets your selection |
| A small change | the agent edits a number in the script | change a parameter in SolidCraft (you or the agent) and save |
| Named sizes and where they came from | parameters at the top, each tagged MEASURED / DATASHEET / ASSUMED | SolidCraft parameters; guesses noted ASSUMED, listed on every build |
| Your saved measurements (`things/`), bolt and fit tables | imported, so a new caliper reading reaches every part | typed into the design; the checking script fails until they match the repo again |
| Repeated detail (teeth, engraving, lattices) | the repo's helpers (`face_teeth`, engraving rules) | SolidCraft's own patterns and features |
| Moving parts | checked at every position in the script; playback in the viewer | every joint position checked in the assembly; no playback yet |
| Which way up it prints | turned onto the bed in the script | a print face set per piece in SolidCraft; files laid flat on export |
| Files you get | `name.step` (+ test-piece `.3mf`) | `name_Piece.step` and `name_Piece.3mf` for every piece |
| Trying another size | `PARAM_width=80 ./venv/bin/python parts/name/name.py` | `PARAM_width="80 mm" ...`, the same command |
| Reviewing a change | a readable Python diff | `git diff` shows the design as text (after setup) |
| Needs | `./setup.sh` | SolidCraft, its `solidcraft-cli`, and the agent allowed to use this folder |

To set it up (once): install SolidCraft (it brings the `solidcraft-cli`
command), re-run `./setup.sh` (so `git diff` can read `.sc` files), let your
agent drive SolidCraft with this folder allowed (Claude Code:
`claude mcp add solidcraft -s user -- solidcraft-cli mcp --allow-path ~/3dprint`,
then restart the agent), and in SolidCraft's Preferences > Assistant turn on
"Let AI agents connect" and add this folder to its allowed folders, and under
Preferences > AI > Agents through MCP turn on "Compact output" (shorter, cheaper
agent replies). Open SolidCraft before starting the agent. Details:
**[Designing a part](docs/designing.md#designing-in-solidcraft)**.

## What you get

For each part, one or more **`.step` files**: the 3D shapes, already turned
the right way up for printing. Drag them into your slicer, pick your material,
and print. The agent's summary tells you which piece is which, what bolts or
inserts to buy, and what to print first.

## What's in this folder

| Folder or file | What it is | Do you touch it? |
| --- | --- | --- |
| `parts/` | Your designs, one folder each, with sketches and print files (and a `.sc` file if you design in SolidCraft) | This is where your work lives |
| `things/` | Measurements of the real things your parts attach to (a roof rack, a rail, a pipe), so the agent never asks twice | The agent fills it in, with your OK |
| `PROJECT.md` | About you: your printer, favourite materials, what you make | The agent fills it in on day one |
| `parts/BACKLOG.md` | Ideas for parts, and parts that are done | Yours to edit |
| `parts/shower_mount/` | A finished example design | Look, or delete |
| `docs/` | These guides | Read |
| `common/`, `scripts/`, `AGENTS.md`, `.agents/skills/`, ... | The toolbox: drawing, checking and viewing tools, and the agent's instructions (`CLAUDE.md` and `.claude/skills` symlink here) | Leave as is |

## Your designs stay yours

Everything you design stays on your computer. Nothing is uploaded anywhere
unless you choose to. For a safe copy, the agent can back everything up to a
**private** GitHub repository that only you can see. The toolbox gets
improvements over time; one command brings them in without touching your
designs. See **[Updates and sharing](docs/sharing.md)**.

Not sure what a word means? **[Glossary](docs/glossary.md)**.

## For tinkerers

Every part is a Python script using [build123d](https://build123d.readthedocs.io).
Each dimension is a named parameter, and the part checks itself. You can work
without an AI too:

```sh
./venv/bin/python scripts/new.py part phone_holder   # start a part: a sketch file + a part script
./venv/bin/python scripts/new.py part phone_holder --solidcraft  # ... shape in a SolidCraft .sc (or set it as the default)
./venv/bin/python parts/phone_holder/layout.py       # draw the sketches (set CONFIRMED to your pick)
./venv/bin/python parts/phone_holder/phone_holder.py # build it: checks, .step files, 3D viewer
./venv/bin/python scripts/render.py phone_holder     # pictures of it in exports/
./venv/bin/python scripts/inspect_model.py model.3mf # health check of a downloaded model
./venv/bin/python scripts/new.py mod my_change model.3mf  # start changing a downloaded model
./venv/bin/python scripts/build_all.py               # re-check every part
./venv/bin/python scripts/printed.py phone_holder "PETG"  # mark the files you printed as phone_holder/v1, v2...
./venv/bin/python scripts/things.py                  # what's measured, and what's still a guess
```

`AGENTS.md` (symlinked as `CLAUDE.md`) is the full workflow that your coding
agent follows, and `docs/viewer.md` covers the viewer and renders.
