---
name: cad-technical-drawings
description: Make the technical drawings of a released part from its SolidCraft model, model/rev-<N>.sc - ISO sheets per body with views, sections, dimensions, notes and title block, exported as a stamped PDF into the versioned folder parts/<name>/technical/rev-<N>/ and checked against the spec. Use after a revision is released, or when the user asks for technical drawings ("planos técnicos", "planos de taller"), shop, manufacturing or fabrication drawings of a part.
---

# Technical drawings

The **spec drawing** (`spec/rev-<N>.html`) shows the design intent and is drawn from the spec, before the model exists. The **technical drawings** are drawn by SolidCraft **from the released model** and are what a workshop or a person checking a print works from. They never change the design: if a drawing shows something wrong, that is a new part revision (skill `cad-revision`).

## Folder and versions
- `parts/<name>/technical/rev-<N>/`: drawings of the released `model/rev-<N>.sc`, same N as the part revision.
- `technical/rev-<N>.<k>/` (`.1`, `.2`…): a **drawing-only correction** of rev. N (a missing dimension, a clipped view), the model unchanged. A changed model is a new part revision, never a `.k`.
- Files, with `<tag>` = `rev-<N>` or `rev-<N>.<k>`:

| File | What |
|---|---|
| `<name>-<tag>.pdf` | every sheet, vector, **stamped** (provenance line + design hash); the deliverable |
| `<name>-<tag>.scdwg` | the editable SolidCraft drawing (only when the model was opened from the project path; see Traps) |
| `<name>-<tag>-<sheet>.png` | preview of each sheet (100 dpi) |
| `<name>-<tag>-<sheet>.dxf` | only on request (CNC, laser) |
| `check.md` | model sha256, drawing checks, dimensions vs spec, result |

- `python3 tools/part_rev.py tech-new <name>` creates the next folder and prints the model's sha256. `tech-issue <name>` checks it and makes it read-only, and notes it in the `CHANGELOG.md` entry. `status` checks every technical-drawing folder.

## Preconditions
- The revision is **released** (`part_rev.py status`): technical drawings document a verified model only.
- Read `spec/rev-<N>.md` (parameters, checks, print orientation), `brief.md` (material, interfaces) and `report.md` (operator notes).

## Steps
1. **Folder:** `python3 tools/part_rev.py tech-new <name>`. Note the printed sha256.
2. **Open the model read-only in its own tab:** `call_command {"id":"doc.open","params":{"path":"<abs>/parts/<name>/model/rev-<N>.sc","new_tab":true,"read_only":true}}`. Pass the returned tab as `document` on later calls. Never save the model.
3. **Plan the sheets** before drawing (write it down):
   - One **part sheet per printed body** (`drawing.sheet.add`, named after the body), plus an **assembly sheet** when the design has several bodies (iso of the assembly, how they go together, the fit clearances).
   - Template `iso-a3-part` (`iso-a4-part` if every view fits at 1:1 or 2:1 on A4). Projection **first angle** (ISO E) unless the user asks for third. Units mm.
   - Per part sheet: a **base view** looking at the face that carries most features (`visual_style: "visible_hidden"`), the projected views needed to show every feature (`drawing.view.projected`; in first angle "below" is the view from above), a **section** through every hole, fastener and fit (`drawing.view.section`), a **detail** of every small fit at 2× or more (`drawing.view.detail`), and an **iso** (`shaded_visible`). Scale: the largest of 1:1, 2:1, 5:1 that fits; hide the other bodies (`hide_bodies`).
4. **Create:** `drawing.create {"name":"<name> rev. <N> technical drawings","template":"iso-a3-part","projection":"first","units":"mm","first_sheet_name":"<body>"}`, then the views. Read each reply's `boundary_mm`: keep 20 mm between views for the dimensions.
5. **Dimension** (`drawing.dimension.add`; picks are 3D points on edges or corners, in model coordinates, **exact** values, not rounded):
   - every interface and functional dimension of the spec that applies to this body, the overall size (`overall`), hole sizes and positions (baseline from a datum face), the fit geometry (dovetail widths and angle, snap hooks);
   - `decimals`: 1 by default, 2 for fits and clearances; holes as `override_text` (`"2× {value} THRU"`), or `drawing.hole_callout` when the hole is a Hole feature;
   - place each dimension **outside** the view: `offset_mm` or `line_through_mm` (paper mm from the sheet's lower-left corner). A dimension whose line runs through a view is a layout fault.
   - no free text in place of a dimension.
6. **Notes and title block:**
   - `drawing.properties.set {"values":{"part_number":"<name>-<body>","revision":"rev. <N>","description":"...","material":"<brief material or operator's choice>"}}`. Never put personal names or emails in the drawing.
   - Sheet note (`drawing.note.add {"anchor":{"sheet":...}}`): FDM, print orientation (face on the bed), the clearance parameters and their values, "dimensions are model nominal; FDM clearances included".
   - Title block `general_tolerances`: `±0.2 mm` (FDM) unless the spec says otherwise; `document_status`: `Issued`.
7. **Check** (all must pass; write them to `check.md`):
   - `drawing.check {}`: no findings of kind `lost`, `ambiguous`, `unmeasurable`, `failed`, `outside_sheet`, `overlapping_views`, `out_of_date`; `empty_field` only for cells deliberately left empty (list them).
   - `coverage`: every solid feature of the body `covered`, or justified in `check.md` (e.g. a fillet shown in the iso).
   - **Dimensions vs spec:** for every spec parameter or check value shown, `drawing.dimension.inspect` → `value` equals the spec value (expected from the spec, never from the model) within its decimals.
   - **Look at every sheet:** export the PNG and read it: nothing clipped, no text over lines or other text, every view labeled, the section lines visible. Fix and repeat.
8. **Export** into `technical/<tag>/` (if the path is refused, export to the allowed temp folder and `cp`; see `CLAUDE.md`):
   - first `drawing.save_file {"path":".../<name>-<tag>.scdwg"}` (editable source; it moves the drawing out of the design, which the stamp needs; see Traps);
   - `drawing.export {"format":"pdf","path":".../<name>-<tag>.pdf","stamp":true}` (every sheet);
   - `drawing.export {"sheet":...,"format":"png","dpi":100,"path":".../<name>-<tag>-<sheet>.png"}` per sheet;
   - `file.verify_export {"path":".../<name>-<tag>.pdf"}` → `status: match`; after any later edit, `save_file` and export again.
9. **check.md** (template below), then `python3 tools/part_rev.py tech-issue <name>` and `status`.
10. **Close the tab without saving** (`document.close` refuses a dirty tab: leave it open and tell the user, never save it) and show the user the PNG previews (`SendUserFile`, `display: "render"`) and the PDF path, in their language.

## check.md
```markdown
# Technical drawings: <name> <tag>

Model: `model/rev-<N>.sc` · sha256: `<64 hex from tech-new>`
Drawing: <template>, first angle, mm · Sheets: <list> · PDF stamp: verify_export match
Result: ALL CHECKS PASS | n CHECKS FAIL (list first)

## Drawing check
| Kind | Count | Note |

## Coverage
| Feature | State | By |

## Dimensions vs spec
| Sheet / view | Dimension | Spec parameter or check | Spec | Drawing | Pass |
```

## Traps verified in this harness (pilot: shelf-switch-box rev. 3)
- **Stamp and `verify_export`:** while the drawing lives inside the design, the stamp hashes the design *with* the drawing and `verify_export` says `changed`. Run `drawing.save_file` (moves the drawing out to a `.scdwg`) **before** the PDF export; then the stamp hashes the model alone and `verify_export` says `match`. The model file is never saved.
- A `.scdwg` names the design file it draws. If the model had to be opened from a temp copy (path refused), it points at that copy: leave the `.scdwg` out and say so in `check.md`.
- Corner picks must be exact model coordinates (`15.53205080756888`, not `15.532`), and a corner must be a real vertex: a point on a circle is not a corner ("no corner at …"). For a hole centre use `{"centre": <point on the circle edge>}`; a point where two edges meet is refused for `radial` ("is on 2 edges").
- `faces` dimensions only run **outside** the faces' extent ("runs beyond their ends"); for an inside size (cavity width, wall in a section) use `linear` between two vertices.
- `baseline` needs 2+ targets; for one, use `linear` with `direction`.
- A cylinder seen end-on takes `radial` (`diameter: true`), not `cylinder`.
- Place every dimension with `line_through_mm` (paper mm, origin lower-left) and move crowded text with `text_to_mm`; there is no delete command for a dimension, so move it instead of re-adding.
- Moving a projected view with `place` unaligns it and shows a "VIEW X" label; hide it with `drawing.view.edit {"set":{"label":{"shown":false}}}`. A new sheet's projected views may show labels too.
- Cylinder/cone features are not Hole features: no `drawing.hole_callout`; use `override_text` (`"2× {value} THRU"`, `"CSK {value} × Ø7.6"`). A number typed in `override_text` is not measured: list it in `check.md`.
- Section label and dimension text collide easily: export the PNG after each sheet and look at it.
- Title block: `drawing.sheet.set {"title_block_overrides":{...}}` per sheet (title, identification_number, material, finish, scale, revision, document_status, date_of_issue, created_by "CAD harness"); `drawing.check` then reports them as `overridden`, which is expected. Leave `legal_owner` empty. Never type a value you did not compute (mass: give the volume from `measure`, the operator picks the material).
