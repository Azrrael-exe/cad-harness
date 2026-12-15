# CAD harness proposal (v3)

Status: phase 1 implemented · 2026-12-11

## Decisions

| # | Topic | Decision |
|---|------|----------|
| 1 | CAD engine | **SolidCraft** (through its MCP server) |
| 2 | Process | **FDM** by default |
| 3 | Part types | Many, depending on use |
| 4 | Deliverable | SolidCraft **.sc** file per revision in `model/` (3MF only on request, not kept) |
| 5 | Workflow | **Intake** interview to gather requirements + **renders** shown to the user |
| 6 | Printer | **Optional.** The operator decides print settings (printer, nozzle, layer, infill). Designs use generic, conservative FDM values. |
| 7 | Language | Every harness file is in **English**; the agent talks to the user in their language. |
| 8 | Versions | One revision number per part. Each spec revision is added to the part's `spec/` folder (`rev-<N>.md` + `rev-<N>.html`, read-only once released); `CHANGELOG.md` is the spec log (`tools/part_rev.py`). Each revision also has its own model, `model/rev-<N>.sc`, read-only once released. The drawing script is versioned too, `drawing/rev-<N>.py`, and reads its values from the spec (single source; `status` flags a drawing older than its spec). Renders go in `renders/rev-<N>/` (`<stage>-<view>.png`), read-only once released. The report is not copied per revision. Works without git. |
| 9 | Technical drawings | Made by SolidCraft's drawing module from the released model, ISO sheets per body, first angle, stamped PDF, checked against the spec (`cad-technical-drawings`). Versioned in `technical/rev-<N>[.<k>]/`. |

## Design principle

SolidCraft ships its own skills (`solidcraft-modeling`, `solidcraft-checking`, `solidcraft-editing`, `solidcraft-mechanisms`…) that cover **how** to drive its commands and its build → check → fix loop. The harness does **not** duplicate them. It adds:

1. **What** to build: intake, brief, and a spec with checks.
2. **FDM domain knowledge**: clearances, thicknesses, orientation, overhangs, materials.
3. **Standard data**: fasteners, inserts, captive nuts, bearings.
4. **Delivery discipline**: renders at fixed points, a check report, and files organized per part.

## Workflow (defined in `CLAUDE.md`)

```
0. Intake          →  brief.md                  ⟵ user confirms
1. Specification   →  spec/rev-<N>.md (parameters + check table with expected values) + drawing
                                                ⟵ user confirms
2. Staged modeling in SolidCraft
      base stage   →  concept RENDER            ⟵ user approves shape/proportion
      stages 2..n  →  checks per stage
3. Verification    →  every check passes (numbers, not screenshots)
4. Final renders   →  iso, front, top; section if there are internals
5. Delivery        →  model/rev-<N>.sc + report.md (+ .3mf with print face, on request)
                       revision released in CHANGELOG.md, its spec and model locked
```

## Layout

```
cad-harness/
├── CLAUDE.md                    # mandatory workflow, rules, language
├── .claude/skills/
│   ├── new-part/                # entry point, orchestrates the steps
│   ├── cad-intake/              # questions by part type → brief.md
│   ├── cad-spec/                # brief → parameters + check table
│   ├── cad-fdm/                 # FDM design rules + matching checks
│   ├── cad-verify/              # check → SolidCraft command, loop, report
│   ├── cad-renders/             # standard views, naming, when
│   ├── cad-deliver/             # .sc, print face, 3mf, report.md
│   ├── cad-revision/            # spec/ revisions, CHANGELOG.md
│   └── cad-technical-drawings/       # ISO technical drawings from the released model → technical/rev-<N>/
├── catalog/                     # fdm-design, fasteners, inserts, bearings, materials (YAML)
├── templates/                   # brief, spec, report, changelog
├── tools/                       # spec_drawing.py, part_rev.py
└── parts/<name>/                # CHANGELOG.md, brief.md, report.md
    ├── spec/                    # rev-<N>.md + rev-<N>.html, one per revision
    ├── drawing/                 # rev-<N>.py, reads spec/rev-<N>.md
    ├── model/                   # rev-<N>.sc, one per revision
    ├── renders/                 # rev-<N>/<stage>-<view>.png, one folder per revision
    └── technical/                    # rev-<N>[.<k>]/ technical drawings (stamped PDF, check.md) of released models
```

## Default FDM checks (every part)

| Check | SolidCraft command | Default criterion |
|---|---|---|
| Minimum thickness | `inspect.thickness` | ≥ 0.8 mm; structural walls ≥ 1.6 mm |
| Overhangs | `inspect.overhang.report {"angle":45}` | no overhang > 45° without support, or justified |
| Recommended orientation | `body.print_face` / `body.print_faces` | `all_set: true` (a recommendation; the operator may change it) |
| Fit clearances | `inspect.holes`, `body_topology` | generic values from `fdm-design.yaml`, as parameters |
| Screw holes | `inspect.holes` | per `fasteners.yaml` |
| Size | `measure` (bbox) | warning (not failure) above a 220 × 220 × 250 mm reference envelope |
| Parametric robustness | `inspect.parameter_sweep` / `check_parameters` | rebuilds across each key parameter's range |
| Interference (assemblies) | `inspect.interference` | `count: 0` |

## Smoke test (2026-12-11)

A 40 × 30 × 6 mm plate with two M3 counterbored holes passed every check. It surfaced, and the skills now record:
- `bridge` on a top-facing counterbore leaves 0.01 mm slivers (the thickness check caught it).
- `timeline.edit` with a wrong field name answers ok and changes nothing; read `timeline.inspect` first.
- `inspect.thickness` is asynchronous and colors the model until cleared.
- `inspect.parameter_sweep` takes plain numbers.
- The SolidCraft MCP server needs `--allow-path` to write into the project.

## Usage model (roadmap)

1. **Phase 1 — development (current):** build and test in this repo, with test parts in `parts/`.
2. **Phase 2 — packaging:** once a pilot part goes through cleanly, package the harness as a Claude Code plugin (skills, commands, catalog, templates).
3. **Phase 3 — real use:** separate workspace projects (one per product or client) that use the plugin, with `/cad-init` creating their `CLAUDE.md` and an optional local catalog overlay.

## Open items
1. ~~Add `--allow-path` to the SolidCraft MCP configuration~~ → done 2026-12-11.
2. ~~Pilot part through the full workflow~~ → `shelf-switch-box`, rev. 3.
3. Optional: put the repo under git as a safety net for reports (spec, model and render revisions do not depend on it).
