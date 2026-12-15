---
name: cad-spec
description: Turn a confirmed brief into the part's spec, parts/<name>/spec/rev-<N>.md, with named parameters, a staged modeling strategy, a print orientation and a check table with computed expected values, plus the dimensioned drawing parts/<name>/spec/rev-<N>.html. Use after intake and before modeling, or whenever the brief or the spec changes.
---

# Specification → spec/rev-<N>.md + spec/rev-<N>.html

The spec of the current revision is `parts/<name>/spec/rev-<N>.md` (highest N); below, "the spec" means that file. Older revisions in `spec/` are never edited.

## Steps
1. Read `brief.md` (it must be confirmed), the `cad-fdm` skill and the relevant catalogs (`catalog/*.yaml`).
2. **Revision**: the spec header says `Revision: rev. <N>`, the current revision in `CHANGELOG.md` (skill `cad-revision`). For a change to a released part, open the new revision first (`tools/part_rev.py new`), which creates the new spec file.
3. **Parameters** (from `templates/spec.md`):
   - One per interface dimension, per thickness and per clearance. English `snake_case` names, each with a comment.
   - FDM clearances are parameters of their own (`slide_clearance`, `press_clearance`) with values from `catalog/fdm-design.yaml`, so the operator can tune them.
   - Derived dimensions are expressions (`outer_width = inner_width + 2*wall`), not numbers.
4. **Modeling strategy**: where the origin goes, symmetry, and one stage per batch (base shape → fillets and shell → holes, cuts and patterns). Follow the order in `solidcraft-modeling`: outside fillets before the shell, holes last.
5. **Print orientation**: choose the face that goes on the bed by the `cad-fdm` rules (largest flat face, loads in the layer plane, no critical overhangs). Justify it in one line. It is a recommendation to the operator.
6. **Checks**: a table with number, check, command, expected value and tolerance.
   - **Compute expected values by hand** from the brief and the catalog (bbox, hole Ø, positions, thicknesses). Never read them from the model.
   - Always include the 8 base checks of the template, plus one per critical interface and one per hole or pattern.
   - Several mating parts: `inspect.interference` (`count: 0`) and `inspect.clearance` with the expected clearance.
7. **Drawing (mandatory, every time the spec is written or changed):** generate `parts/<name>/spec/rev-<N>.html`, the dimensioned views of the spec.
   - Script: `parts/<name>/drawing/rev-<N>.py`, one per revision (`tools/part_rev.py new` copies the previous one). It starts with `SPEC = load_spec(__file__)` and `P = SPEC`: **every value comes from the spec's Parameters table** (expressions evaluated, trig in degrees), so the script holds no numbers of its own. It computes the geometry from `P[...]` (never from the model) and uses the shared helpers in `tools/spec_drawing.py` (`View` with dimensions, leaders, section hatch; `arc_pts`; `page(..., spec=SPEC)`). For a new part, copy the closest existing part's script as a start.
   - `load_spec` stops if a parameter's Expression and Value columns disagree, or if the script asks for a parameter the spec does not have: fix the spec, not the script.
   - Views: front, the key section(s), a side view with hidden edges, each part from the face that carries its features, a scaled detail of every fit (dovetail, snap, press), a section through each fastener. Dimension labels carry the parameter name.
   - The page states the spec revision and status (`SPEC.rev`, `SPEC.status`) and repeats the spec's parameter and check tables (taken from the spec file by `page`). It also records a hash of the spec and the script: `tools/part_rev.py status` reports a drawing older than its spec.
   - Run `python3 parts/<name>/drawing/rev-<N>.py`, open the page in the browser and look at **each view** zoomed in: nothing clipped, no overlapping labels, the geometry matches the spec. Fix and regenerate until it is clean.
   - Send it with `SendUserFile` (`display: "render"`).
8. **Log**: fill the revision's `CHANGELOG.md` entry (brief, parameter and check changes; `tools/part_rev.py diff` against the last released revision).
9. Show the user the parameter table, the check table, the drawing and, for a change, the log entry (in their language). **Gate:** they confirm. Then set `Status: confirmed` in the spec and in the log entry, and regenerate the page (the status comes from the spec).

## Golden rule
If a check cannot be written with an expected number, the requirement is not clear: go back to the brief.
