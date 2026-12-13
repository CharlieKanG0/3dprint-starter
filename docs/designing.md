# Designing a part

How to get the best out of designing with your AI agent. If you haven't set up
yet, start with **[Getting started](getting-started.md)**.

## Describe what you need

The more the agent knows up front, the fewer questions it asks. A good request says:

- **What it's for.** *"Hold a shower head on the side of my roof rack."*
- **What it attaches to,** and how: screws, bolts, clips, a slot or rail.
- **What it holds** or does: sizes, weight, how often it moves.
- **What matters to you.** *"Must fold away when driving"*, *"no visible
  screws"*, *"quick to remove"*.
- **Material,** if you know: PETG for general use, ASA for outdoors and in
  the sun, the "CF" versions for stiff, precise parts.

Don't worry about getting it all: the agent asks for what's missing. You can
also say *"assume the rest"*, and it picks sensible values and lists every
guess so you can check them later.

Starting from a model someone else made? See
**[Changing a model you downloaded](modifying.md)**.

## Photos help more than words

- **Where it goes:** the spot it attaches to, from a little way back.
- **Up close:** the rail, slot, pipe or edge it clamps onto.
- **What it holds,** next to something for scale (your hand, a ruler, a coin).
- **The existing part,** if you're replacing or improving one.

**Product links work too.** Paste the link to something you bought (a shower
head, recovery boards, a bike light) and the agent reads the spec sheet and
photos itself before asking you anything.

## Measuring

Digital calipers make this easy. Measure in millimetres:

- **Round things** (handles, pipes, tubes): measure across, where the part
  will grip. Measure twice, in different directions.
- **Slots and rails:** the opening width, the width inside, and the depth.
- **Holes:** the inside diameter, and the distance between hole centres.
- **Distances:** a tape measure is fine for big things. Say "about".

Don't have calipers? A ruler and "about" works for a first try, and the agent
will design in a little extra room for adjustment.

## Choosing between options

Before modelling anything, the agent draws two or three **sketches**, labelled
A, B and C. They're flat diagrams with real sizes, showing where the part
sits and how it works. It recommends one and explains the trade-offs. If you
already have a part that did the same job, it also tells you which of the old
one's features the new one leaves out, so nothing disappears quietly.

For a part that moves or adjusts, the agent first asks how you use it (how
often you change it, by hand or with a tool) and lists every place each
movement could happen, including where the part bolts on. So the options
differ in how the part works, not just in how a joint locks. If you turn one
down as too big, it says which feature causes the size before cutting
anything, so the parts you liked stay.

- **Reply with a letter.** *"B."*
- **Or a letter plus changes.** *"B, but put the knob on the other side."*
- **Or ask for something else.** *"None of these, can it clip on instead of bolting?"*

"Yes" isn't an answer to "A or B?". The agent will ask which one you mean.
If you add a new feature halfway through ("make it fold", "make it
telescopic"), it sketches options for that too before building it.

## Checking the 3D model

The model opens in a viewer (an Orca tab, VS Code, or your browser):

- **Drag** to spin, **scroll** to zoom. Press **5** for an angled view and **r** to fit it to the window.
- The list on the left shows each piece. Click the eye icon to hide one and
  see inside.
- For designs with moving pieces, use the **Play / Pause** button and timeline
  slider at the bottom of the viewer to watch how parts slide, fold, or lock.
- Look for anything that doesn't match the real world: a knob that would hit
  the wall, a hole facing the wrong way, a part that looks too thin.

The agent aims for two things on every part: smooth, flowing shapes that
follow the way the load travels, and as much strength as it can get for the
weight. It tells you what each part weighs and how strong it is.

Say what you see in plain words: *"the knob is on the wrong side"*, *"can the
arm be thicker?"*

## Designing in SolidCraft

SolidCraft is an optional CAD app you can watch and click. Pick it when you'd
rather see the model being built, nudge it by hand, or point at a face and say
"make this thicker". Everything else stays the same: options first, your
letter, the same checks, the same print files.

**Make it your default** with one line in `PROJECT.md`:
`- **Default shape route:** solidcraft`. New parts then start as SolidCraft
designs unless you ask for Python on a particular part. The README has a
table of everything that differs between the two routes.

**How it works.** The part's folder holds a SolidCraft design file
(`parts/<name>/<name>.sc`) instead of Python shapes. That file is the source:

1. The agent sketches options and you pick one, as for any part.
2. The agent starts the part with `scripts/new.py part <name> --solidcraft`.
   That makes the sketch file, an empty design and a short checking script.
3. The model gets built in SolidCraft, while you watch:
   - by the agent, which drives the app directly,
   - by SolidCraft's own Assistant, which you chat with inside the app,
   - or by you.

   Model each piece where it sits when assembled (for a roof-rack part, the
   slat's top at height 0), give each piece a name and a face to print on,
   and put "ASSUMED" in the note of any size that's a guess.
4. Save. The checking script re-exports every piece from the design without
   opening the app, and checks it like any part:
   - it's one solid piece,
   - it's the right size,
   - it lies flat on the bed,
   - it fits your printer.

   It writes a `.step` and a `.3mf` per piece.
   You watch the model appear in the SolidCraft window while it's built.
   When the checks have run, the checked pieces also open in the 3D viewer tab,
   the same view the Python route gives you.
5. Sizes the design shares with your saved measurements (a slot spacing, a
   bolt head) are typed into SolidCraft, so the checking script compares them
   with `things/` and the hardware tables. A new caliper reading fails the
   build until the design is updated to match. With Python, the part imports
   them and nothing can drift.
6. If the part fits something (a roof rack, a rail), the agent's fit check
   reads its sizes straight from the design's parameters. It tests every
   joint position and the load, so a change in SolidCraft reaches the checks
   without anything being retyped.
7. To change something, click the face in SolidCraft and tell the agent what
   to do (it sees your selection), or change it yourself. Save, and the checks
   run again. Nobody edits the exported files by hand.

**Trying another size without changing the design:**
`PARAM_grip_d="24 mm" ./venv/bin/python parts/<name>/<name>.py` builds and
checks it with that value and writes nothing.

**Setting it up (once):**

- Install SolidCraft. It brings the `solidcraft-cli` command the checks use.
- Run `./setup.sh` again. `git diff` can then show what changed inside a
  `.sc` file.
- Let your coding agent drive SolidCraft with this folder allowed. For Claude
  Code: `claude mcp add solidcraft -s user -- solidcraft-cli mcp --allow-path <this folder>`.
  Then restart the agent. Without the allowed folder, SolidCraft can only save
  into its own recovery folder.
- In SolidCraft, open Preferences > Assistant, turn on "Let AI agents
  connect", and add this folder to the allowed folders.
- In SolidCraft, turn on Preferences > AI > Agents through MCP > "Compact
  output". The agent's conversation with SolidCraft gets shorter, so it costs
  less and goes faster.
- Open SolidCraft before you start the agent, so it builds in the window you
  can see from its first step.
- Optionally, give SolidCraft's Assistant a short brief with your
  measurements and house rules in its instructions box. Keep the brief next to
  your designs so it's easy to update.

**A model from another CAD app** (Fusion, Onshape) can get the same checks:
export one `.step` per piece in its assembled position, plus one `.3mf` per
piece laid on its print face, and the agent loads them with
`common/external.py`.

## Printing and testing the fit

- **Pre-flight slicer check:** After arranging parts and setting supports in
  Bambu Studio or OrcaSlicer, save your project (`.3mf`) and ask the agent to
  check your settings (`scripts/check_3mf.py`). It verifies part counts, colors,
  placed bed fit, and catches support/temperature traps before you hit Print.
- **Print the critical piece first,** the one that has to fit something
  (a clip, a joint, a pocket for a nut). It's quicker than printing the whole
  thing and finding one bit doesn't fit. When the fit is in the middle of a
  big part, ask for a **test piece**: a thin slice through just that spot,
  printed in minutes.
- The agent's summary lists **hardware to buy** (screws, bolts, nuts, springs,
  brass inserts) with sizes.
- **Report fits with numbers when you can:** *"loose by about 1 mm"*, *"the
  bolt won't go through"*, *"snaps on but too tight to remove"*.
- When something fits, say so. The agent marks the part as done.
- **Coming back another day?** Each unfinished part notes what it is waiting
  on (your pick of a sketch, a measurement, a test print). Ask *"where did we
  leave the shovel mount?"* and the agent starts from there.

## Measurements the repo remembers

When you describe something you'll design for again (your roof rack, your
desk, a rail), the agent offers to save its measurements in the **`things/`**
folder. After that, future parts use the saved numbers and it doesn't ask
again. Numbers that were guesses are marked, and you can ask *"what do I still
need to measure?"* for a checklist for your next go with the calipers.

## Tips

- **One part per conversation** keeps things clear. Your printer, materials
  and saved measurements live in the repo, so every agent session has them.
- **Ideas for later?** Ask the agent to *"add it to the backlog"*.
- **Start small.** A hook or clip teaches you the loop in one evening.
- **Ask why.** *"Why option B?"*, *"why is this part split in two?"* The
  agent explains its reasoning.
