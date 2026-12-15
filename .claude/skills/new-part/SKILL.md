---
name: new-part
description: Entry point for designing a new part for FDM printing in SolidCraft. Use when the user asks to design, create or model a part, bracket, box, enclosure, adapter, replacement part or similar (in any language, e.g. "diseña una pieza", "nueva pieza"). Orchestrates intake, specification, modeling, verification, renders and delivery.
---

# New part

Follow the steps in order. Each step has its own skill; load it when you reach the step. Do not skip gates. Talk to the user in their language; write every file in English.

1. **Name and folder.** Pick a short kebab-case English name (`tube-camera-mount`) and create `parts/<name>/` and `parts/<name>/renders/rev-1/`. Start `CHANGELOG.md` with `rev. 1 — <date> — draft` (skill `cad-revision`); the spec goes in `spec/`.
2. **Intake** → skill `cad-intake`. Output `brief.md`. **Gate:** the user confirms the brief.
3. **Specification** → skill `cad-spec` (uses `cad-fdm` and `catalog/`). Output `spec/rev-<N>.md` and its dimensioned drawing `spec/rev-<N>.html` (regenerated on every spec change). **Gate:** the user confirms parameters, checks and drawing.
4. **Modeling** → read `skill_reference {"skill":"solidcraft-modeling"}` (SKILL.md and reference.md) if you have not done so this session.
   - `inspect_design {"measure":false,"sketches":false}` to see what is open.
   - Create the part in a new tab: `call_command {"id":"file.new","params":{"name":"<name>","new_tab":true}}`. Pass the returned `document_id` as `document` on later calls.
   - Build in stages (`batch` with `report: true`, `verbose: false`), spec parameters first.
   - **After the base shape:** concept render (skill `cad-renders`) and show it. **Gate:** the user approves shape and proportions before details.
   - Save early: `file.save_as {"path":"<absolute path>/parts/<name>/model/rev-<N>.sc"}` (current revision), then `file.save` after each stage (see "Configuration" in `CLAUDE.md` if the path is refused).
5. **Verification** → skill `cad-verify`. Repeat build → check → fix until everything passes.
6. **Final renders** → skill `cad-renders`.
7. **Delivery** → skill `cad-deliver`. It releases the revision in `CHANGELOG.md` and locks its spec files.
8. **Technical drawings** (when the user wants them) → skill `cad-technical-drawings`: `technical/rev-<N>/` from the released model.

If the user brings a part already under way or asks for a change, follow "Changing a part" in skill `cad-revision` first (a released part gets a new `spec/rev-<N+1>.md` and a log entry), then enter at the matching step. The brief, the current spec and its drawing must exist and be current before the model is touched.
