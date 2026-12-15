---
name: cad-verify
description: Run the check table in the part's current spec (parts/<name>/spec/rev-<N>.md, highest N) against the SolidCraft model, compare expected vs measured, and drive the build-check-fix loop until every check passes. Use after each modeling stage and before delivery.
---

# Verification

Complements SolidCraft's `solidcraft-checking` skill (`skill_reference {"skill":"solidcraft-checking","file":"reference/check-loop.md"}`), which is the command reference.

## Loop
1. Read the check table in the current spec (`spec/rev-<N>.md`, highest N). Expected values live there and are **never changed to make a check pass**. If an expected value was miscalculated, fix it in the spec, explain why and tell the user.
2. Run the checks in as few calls as possible. Most can be steps of one `batch` (`measure`, `inspect.*` commands). `screenshot` and `body_topology` cannot be batch steps.
3. Record each result: expected, measured, pass.
4. For each failure: the cause in one line, then fix **the cause** (`timeline.edit` or `parameters.change`; do not rebuild) and run **every** check again, not only the failed one.
5. Repeat until everything passes. If something still fails after 3 attempts, stop and tell the user what you tried.

## Command per check
| Check | Command | What to read |
|---|---|---|
| Envelope and bodies | `measure {"summary":true}` | `bbox`, body count, `closed` |
| Healthy timeline | `inspect_design {"measure":false,"sketches":false,"timeline":"summary"}` | no `error`/`warning`; sketches at `dof: 0` |
| Holes | `inspect.holes {"body":...}` | `diameter`, `center`, `axis`, `depth`, `through`, `counterbore` |
| Cylinders and bosses | `body_topology {"body":...,"faces":"cylinders"}` | `radius`, `origin`, `axis` |
| Thickness | `inspect.thickness {"min":"<wall_min> mm"}` | `thinnest.thickness`, `below_min` |
| Overhangs | `inspect.overhang.report {"angle":45}` | `face_count`, `total_area_mm2`, steepest angle and where |
| Print face | `body.print_faces {}` | `all_set` |
| Interference | `inspect.interference {}` | `count: 0` |
| Clearance between parts | `inspect.clearance {"clearance":<c>}` | pairs in `near` |
| Parametric | `inspect.parameter_sweep {"parameter":..., "from":<n>, "to":<n>, "steps":3}` or `check_parameters` | `summary.failed: 0` |

## Traps verified in this harness
- `inspect.thickness` is **asynchronous**: the first call may answer only `measuring: [...]`. Call it again until it returns `thinnest`. Then **turn it off** (`inspect.thickness {"clear":true}`): it leaves the model colored and spoils renders.
- `inspect.parameter_sweep`: `from` and `to` are **plain numbers** (`20`), not `"20 mm"`.
- `timeline.edit` with a wrong field name answers ok and changes nothing (`recomputed: 0`, `changed: false` in the report). Before editing, read the definition with `timeline.inspect {"feature":...}` and use the nested path (e.g. `{"hole.bridge": null}`).

## SolidCraft reminders
- A cut that "succeeded" but changed no body **did not cut**: read the batch `report`.
- `measure` does not say where a feature is: for positions use `inspect.holes` or `body_topology`.

## Output
The expected / measured / pass table goes to the user (in their language) and then into `report.md` (skill `cad-deliver`). If anything fails, that goes **first**.
