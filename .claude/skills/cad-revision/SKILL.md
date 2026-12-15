---
name: cad-revision
description: Keep the revisions and the spec log of a part - per revision a spec in parts/<name>/spec/ (rev-<N>.md + rev-<N>.html) and a SolidCraft model in parts/<name>/model/rev-<N>.sc, plus parts/<name>/CHANGELOG.md. Use when starting a part, whenever an existing part changes (new requirement, fit fix, print feedback), at delivery, and when the user asks what changed or for an older spec.
---

# Revisions and spec log

## Model
- **One revision number per part** (`rev. 1`, `rev. 2`…) covers brief, spec, drawing and model.
- **`parts/<name>/spec/`** holds every revision of the spec, one file each: `rev-<N>.md` and its drawing `rev-<N>.html`. Modifications are **added** as a new file; the **current spec is the highest N**. Nothing else goes in `spec/`.
- **`parts/<name>/CHANGELOG.md`** is the spec log, newest first, from `templates/changelog.md`. Header line, exactly: `## rev. <N> — <YYYY-MM-DD> — <status>`. It says why each revision exists and what changed.
- **Statuses:** `draft` (spec being written) → `confirmed` (user passed the spec gate) → `released` (every check passes, delivered). `superseded`: replaced before release.
- **`parts/<name>/model/`** holds the SolidCraft model of every revision, `rev-<N>.sc`. The design is always saved to the current revision's file.
- **`parts/<name>/drawing/`** holds the drawing script of every revision, `rev-<N>.py`. It reads `spec/rev-<N>.md` and writes `spec/rev-<N>.html` (skill `cad-spec`).
- **Released spec, drawing, model and render files are read-only** (`release` locks them). Never edit, delete, rename or save over an older `spec/rev-<N>.*`, `drawing/rev-<N>.py`, `model/rev-<N>.sc` or `renders/rev-<N>/`; a change is always a new revision.
- **Labels:** `spec/rev-<N>.md`, `brief.md` and `report.md` carry `Revision: rev. <N>` in their first lines; the drawing script takes its revision from its file name. `report.md` may lag until delivery.
- **`parts/<name>/renders/rev-<N>/`** holds the renders of each revision (`<stage>-<view>.png`, skill `cad-renders`).
- **`parts/<name>/technical/rev-<N>[.<k>]/`** holds the technical drawings of each released model (skill `cad-technical-drawings`; `part_rev.py tech-new` / `tech-issue`). `.k` is a drawing-only correction; a model change is a new part revision.
- The brief and the report stay at the part root and are always the current revision; they are not copied per revision. 3MF exports are not kept in the part folder.

## Tool (`tools/part_rev.py`)
- `status <name>`: current revision, spec, drawing, model and render files and their locks, labels, broken render links in the report, and drawings older than their spec or script. Run it before and after any change; it exits 1 on a problem.
- `new <name> [--origin "..."] [--summary "..."]`: open rev. N+1 after a released rev. N. Copies `spec/rev-N.md` to `spec/rev-<N+1>.md` as a draft, `drawing/rev-N.py` to `drawing/rev-<N+1>.py`, and `model/rev-N.sc` to `model/rev-<N+1>.sc` (editable), creates `renders/rev-<N+1>/`, adds a draft entry at the top of the log, and moves the brief label.
- `release <name>`: at delivery. Checks a confirmed spec, a drawing generated from the current spec and script, `model/rev-<N>.sc`, `renders/rev-<N>/final-iso.png`, and a report for this revision with ALL CHECKS PASS; sets the entry to `released` with today's date and makes the spec, drawing, model and render files read-only. `--accept-failing` only if the user accepted delivery with failing checks.
- `diff <name> <A> [<B>]`: parameter and check table changes between two revisions, as Markdown rows for the log.

## New part
At step 1 of `/new-part`, create `CHANGELOG.md` from the template with `rev. 1 — <date> — draft`, origin `user request`, a one-line summary and "Initial design" as the reason. The spec is `spec/rev-1.md`, the model `model/rev-1.sc`, the renders `renders/rev-1/`; the brief is labeled `rev. 1`.

## Changing a part (any change to brief, spec or model)
1. `status`. If the current revision is `released`: `new <name> --origin "..." --summary "..."`. If it is still `draft` or `confirmed` (never released), keep working in the same `spec/rev-<N>.md` and set it (spec and log entry) back to `draft`.
2. Fill **Why** in the log entry before editing anything else: what the user asked or what the print showed.
3. Update the brief (if a requirement changed) and `spec/rev-<N>.md`, then regenerate the drawing (skill `cad-spec`).
4. Fill **Brief changes**, **Parameter changes** and **Check changes**: `diff <name> <N-1>` gives the rows; add a reason to each. Expected values in changed checks are recomputed by hand, as always.
5. Spec gate with the user → `Status: confirmed` in the spec and the log entry; regenerate the drawing.
6. In SolidCraft, open `model/rev-<N>.sc` in a new tab (or, if the old revision is open, `file.save_as` to the new file **before** the first edit, so the released file is never touched). Model, verify, renders (`change-<what>`), deliver (skill `cad-deliver`), which releases the revision.

Small changes count too: a clearance nudged after a test print is a new revision with origin `print feedback`, and the log is where the operator finds why the number moved.

## Release (from `cad-deliver`)
1. `report.md` says `Revision: rev. <N>` and the result.
2. Log entry: fill **Verification** (n of m checks pass, failures first).
3. `python3 tools/part_rev.py release <name>`, then `status` must say OK.

## Older revisions
- What changed and why: the log. Numbers: `diff`.
- To look at an older design, open `model/rev-<N>.sc` in a new tab and do not save it (it is read-only).
- To go back to it, open a new revision (origin `rollback to rev. <N>`), copy the old spec and model over the new `spec/rev-<M>.md` and `model/rev-<M>.sc`, and fix their labels; never edit the old files.
- Revisions from before this log have no spec or model file: listed as `superseded`, "reconstructed; no files kept".
