# CAD Harness

A [Claude Code](https://claude.com/claude-code) harness for designing mechanical parts for **FDM 3D printing** in **SolidCraft**.

You describe a part in plain language ("a box that slides under a shelf and holds a light switch"). Claude interviews you, writes a parametric spec with checks, models the part in SolidCraft, verifies it with SolidCraft's analysis commands, shows you renders, and delivers a versioned `.sc` model. On request it also makes ISO technical drawings as a stamped PDF.

The harness is made of skills, catalogs, templates and two Python tools. It changes how Claude works in this folder. It is not an app.

## What it gives you

- **A fixed workflow with gates.** Claude does not model without a confirmed brief and spec, and does not call a part done while a check fails.
- **Parametric models.** Every dimension that may change is a named parameter (`wall`, `slide_clearance`), and FDM clearances are always parameters the operator can tune.
- **Verification by numbers.** Each spec has a check table. Expected values come from the brief and the catalogs, never from the model. Measured values come from SolidCraft (`measure`, `inspect.holes`, `inspect.thickness`, `inspect.interference`…). Renders are for you to look at, not proof.
- **Catalog data.** Screws, nuts, heat-set inserts, bearings, materials and generic FDM design values live in `catalog/*.yaml`. Claude does not invent dimensions.
- **Revisions.** Every change is a new revision with its own spec, spec drawing, model, renders and changelog entry. Released files become read-only.
- **Technical drawings.** ISO sheets made by SolidCraft from the released model: views, sections, dimensions and title block, checked against the spec.

## Requirements

- [Claude Code](https://claude.com/claude-code): the CLI, the desktop app or an IDE extension.
- SolidCraft, with its MCP server (`solidcraft-cli mcp`) connected to Claude Code.
- Python 3 for the tools in `tools/`. They use the standard library only.

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/Azrrael-exe/cad-harness.git
   ```
2. Add SolidCraft's MCP server to Claude Code. Allow it to write inside this folder, so models and renders save straight into `parts/`:
   ```bash
   claude mcp add solidcraft -- /Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli mcp --allow-path "$PWD/cad-harness"
   ```
   Without `--allow-path`, SolidCraft only writes to a temporary folder, and Claude has to copy each file into the project.
3. Open SolidCraft, then start Claude Code in the repository folder:
   ```bash
   cd cad-harness && claude
   ```
   Claude reads `CLAUDE.md` and the skills in `.claude/skills/` automatically.

## Usage

### Design a new part

Ask for it in any language, or run the entry skill:

```text
/new-part a wall bracket for a 20 mm round tube, two M4 screws
```

Claude then goes through these steps:

| Step | Skill | What happens | You decide |
|---|---|---|---|
| 0. Intake | `cad-intake` | Questions about function, interfaces, loads, environment and constraints → `brief.md` | confirm the brief |
| 1. Spec | `cad-spec` | Named parameters, modeling strategy, print orientation and a check table with computed expected values → `spec/rev-1.md`, plus a dimensioned drawing `spec/rev-1.html` | confirm the spec |
| 2. Modeling | `cad-fdm` + SolidCraft's own skills | The part is built in its own SolidCraft tab; a concept render follows the base shape | approve the concept |
| 3. Verification | `cad-verify` | Table of expected, measured and pass for every check; build, check and fix until all pass | — |
| 4. Renders | `cad-renders` | Final iso, front, top and section renders → `renders/rev-1/` | — |
| 5. Delivery | `cad-deliver` + `cad-revision` | `model/rev-1.sc` with the print face marked, `report.md` for the operator; the revision is released | — |
| 6. Technical drawings | `cad-technical-drawings` | On request: ISO sheets as a stamped PDF → `technical/rev-1/` | — |

Your other open SolidCraft designs are never replaced, closed or saved over.

### Change an existing part

Say what should change, for example "the box is too loose, make the slide tighter". Claude:

1. reads the part's brief, current spec and `CHANGELOG.md`;
2. opens a new revision (`tools/part_rev.py new`) and writes down why;
3. updates the spec and its checks, and regenerates the spec drawing, **before** touching the model;
4. edits the model, runs the full verification again, and releases the new revision.

The previous revision stays unchanged and read-only.

### Technical drawings

After a revision is released, ask for "technical drawings" (also "planos técnicos" or "shop drawings"). By default Claude uses ISO A3 sheets, first-angle projection, general tolerances of ±0.2 mm, one sheet per printed body and 2:1 scale. It checks every drawing dimension against the spec, exports a PDF stamped with the model's hash, and verifies the stamp against `model/rev-<N>.sc`.

### 3MF files

Ask for a 3MF when you want to slice. It is exported outside the part folder; the `.sc` file is the deliverable.

## Part folders

Parts live in `parts/<name>/`. Its contents are **ignored by git** (only `parts/.gitkeep` is tracked): parts are your local work, and this repository holds only the harness.

```text
parts/<name>/
  brief.md                            requirements from the intake
  CHANGELOG.md                        why each revision exists and what changed
  report.md                           checks and notes for the operator (current revision)
  spec/rev-<N>.md, spec/rev-<N>.html  spec and dimensioned drawing of each revision
  drawing/rev-<N>.py                  script that draws spec/rev-<N>.html from the spec
  model/rev-<N>.sc                    SolidCraft model of each revision
  renders/rev-<N>/<stage>-<view>.png  concept, change-<what> and final renders
  technical/rev-<N>[.<k>]/            technical drawings of a released model (.k = drawing-only fix)
```

The current revision is the highest N. Revision statuses: `draft` → `confirmed` (you approved the spec) → `released` (verified and delivered), or `superseded`.

## Tools

`tools/part_rev.py` manages revisions. Claude runs it, but you can too:

```bash
python3 tools/part_rev.py status <name>             # files, labels, locks, stale drawings; exit 1 on problems
python3 tools/part_rev.py new <name>                # open rev. N+1 after a released rev. N
python3 tools/part_rev.py release <name>            # release the current revision and lock its files
python3 tools/part_rev.py diff <name> <A> [<B>]     # parameter and check changes between two specs
python3 tools/part_rev.py tech-new <name>           # next technical-drawing folder of a released revision
python3 tools/part_rev.py tech-issue <name>         # check and issue (lock) a technical-drawing folder
```

`tools/spec_drawing.py` holds the shared helpers of the spec drawing scripts. Each `drawing/rev-<N>.py` reads its values from `spec/rev-<N>.md`, so the spec is the only source of the numbers.

## Repository layout

```text
CLAUDE.md          rules and workflow Claude follows in this folder
.claude/skills/    workflow skills (new-part, cad-intake, cad-spec, cad-fdm, cad-verify,
                   cad-renders, cad-deliver, cad-revision, cad-technical-drawings)
catalog/           fasteners, inserts, bearings, materials and generic FDM design values
templates/         brief, spec, report and changelog templates
tools/             part_rev.py and spec_drawing.py
docs/              design proposal and decisions
```

## Conventions

- Every harness file is in English. Claude talks to you in your language.
- Units are mm and degrees, Z is up, and symmetric parts are centered on the origin.
- Print settings (printer, layer height, infill, final orientation) belong to the operator. Designs use the generic values in `catalog/fdm-design.yaml`, with clearances as parameters.
- A catalog item that is missing gets added with `verify: true` until someone checks it against a datasheet.
