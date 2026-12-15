---
name: cad-deliver
description: Close out a part - save the revision's SolidCraft model (model/rev-<N>.sc) with the print face marked, write parts/<name>/report.md with the checks and notes for the operator, and export 3MF only on request. Use when every check passes.
---

# Delivery

## Preconditions
- Every check in the current spec (`spec/rev-<N>.md`) passes (skill `cad-verify`). If one fails and the user accepts delivery anyway, the report says so **at the top**.
- Final renders done (skill `cad-renders`).

## Steps
1. **Print face** marked on every body: `body.print_faces` → `all_set: true`.
2. **Clean parameters**: nominal spec values (revert anything changed for testing), a comment on every user parameter, every feature named.
3. **Save** in the part's tab to the current revision's model: `call_command {"id":"file.save_as","params":{"path":"<absolute path>/parts/<name>/model/rev-<N>.sc"}}` if the document points anywhere else, `file.save` otherwise. Confirm the file exists.
4. **Report**: `parts/<name>/report.md` from `templates/report.md`, labeled `Revision: rev. <N>`:
   - the check table (expected, measured, pass);
   - notes for the operator: recommended orientation, whether supports are needed, suggested material, and **which clearance parameters to tune** if the fit is too tight or too loose;
   - links to the renders, and open assumptions.
5. **3MF** (only on request): `call_command {"id":"file.export","params":{"path":"<path the user names, or the scratchpad>/<name>-rev-<N>.3mf","lay_on_print_faces":true}}`. Print files are not kept in the part folder; the report says how to export them from `model/rev-<N>.sc`.
6. **Release** (skill `cad-revision`, "Release"): fill Verification in the `CHANGELOG.md` entry, run `python3 tools/part_rev.py release <name>`, then `status` must say OK. Delivery is not done until the revision is released.
7. Tell the user the result in a few lines, in their language: revision, file, checks, and what remains open.
