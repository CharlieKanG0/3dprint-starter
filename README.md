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

Every part goes through the same steps, whichever way its 3D shape is made.
You only ever decide; the agent draws, builds and checks.

```mermaid
flowchart TD
    A["You describe the part<br/>photos, measurements, product links"] --> B["Agent reads things/<br/>(your saved measurements)<br/>and asks what's missing"]
    B --> C["Agent sketches options A, B, C<br/>layout.py"]
    C --> D{"You pick a letter<br/>+ changes"}
    D -->|recorded as CONFIRMED| E{"How is the 3D shape made?"}
    E -->|default| F["Python script<br/>parts/name/name.py<br/>(build123d)"]
    E -->|you prefer clicking| G["SolidCraft design<br/>parts/name/name.sc<br/>(optional app)"]
    E -->|you downloaded it| H["Downloaded .3mf/.stl<br/>parts/name/source/"]
    F --> I["Same checks for all three<br/>one solid, size, holes,<br/>flat on the bed, fits the printer"]
    G --> I
    H --> I
    I --> J["Fit + strength checks<br/>assemblies/: against things/,<br/>every joint position, 4x safety"]
    J --> K["3D viewer + pictures<br/>you look, say what to change"]
    K -->|change| E
    K -->|happy| L["Print the test piece first"]
    L --> M["Tell the agent how it fit"]
    M -->|"corrections saved to<br/>things/ and tolerances"| B
```

### Optional: designing in SolidCraft

SolidCraft is a parametric CAD app with an AI
interface. If you'd rather see and click the model while it's being built,
a part's shape can live in a SolidCraft design file instead of a Python
script. The rest stays the same: sketch first, the same checks, the same
print files. The design file is the source; the repo never edits it, it
only re-exports and checks it.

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
    Agent->>Repo: new.py part name --solidcraft<br/>(empty name.sc)
    Agent->>App: builds the model over MCP<br/>(or you, or its Assistant)
    App->>Repo: saves parts/name/name.sc
    Agent->>CLI: name.py: re-export every body
    CLI->>Repo: name_Body.step + name_Body.3mf
    Agent->>Repo: checks: solid, size, bed, fit vs things/, strength
    Agent->>You: results + 3D view
    You->>App: click a face: "make this thicker"
    App->>Repo: save, and the checks run again
```

Who holds what:

| Step | Python route | SolidCraft route |
| --- | --- | --- |
| Options sketch + your pick | `layout.py` (`CONFIRMED`) | same |
| The 3D shape | `name.py` (build123d) | `name.sc`, edited in SolidCraft |
| Named sizes ("grip 23 mm, ASSUMED") | parameters at the top of `name.py` | SolidCraft parameters + their comments |
| Print files | written by `name.py` | written by `name.py` from the `.sc`, headless |
| Fit against your roof rack, joints, strength | `assemblies/` | same, reading sizes from the `.sc` |
| Trying another size | `PARAM_width=80 ./venv/bin/python parts/name/name.py` | `PARAM_width="80 mm" ...`, same command |

To set it up (once): install SolidCraft (it brings the `solidcraft-cli`
command), re-run `./setup.sh` (so `git diff` can read `.sc` files), let your
agent drive SolidCraft with this folder allowed (Claude Code:
`claude mcp add solidcraft -s user -- solidcraft-cli mcp --allow-path ~/3dprint`,
then restart the agent), and in SolidCraft's Preferences > Assistant turn on
"Let AI agents connect" and add this folder to its allowed folders. Details:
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
./venv/bin/python scripts/new.py part phone_holder --solidcraft  # ... with its shape in a SolidCraft .sc
./venv/bin/python parts/phone_holder/layout.py       # draw the sketches (set CONFIRMED to your pick)
./venv/bin/python parts/phone_holder/phone_holder.py # build it: checks, .step files, 3D viewer
./venv/bin/python scripts/render.py phone_holder     # pictures of it in exports/
./venv/bin/python scripts/inspect_model.py model.3mf # health check of a downloaded model
./venv/bin/python scripts/new.py mod my_change model.3mf  # start changing a downloaded model
./venv/bin/python scripts/build_all.py               # re-check every part
./venv/bin/python scripts/things.py                  # what's measured, and what's still a guess
```

`AGENTS.md` (symlinked as `CLAUDE.md`) is the full workflow that your coding
agent follows, and `docs/viewer.md` covers the viewer and renders.
