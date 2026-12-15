---
name: cad-renders
description: Produce, save and show the user renders of the part in SolidCraft (concept after the base shape, major changes, and the final iso/front/top/section set). Use whenever the part should be shown or the user asks to see it.
---

# Renders

Renders let the user **see** and approve; they are **not verification**.

## How
- **Turn analyses off first** (`inspect.thickness {"clear":true}`, `inspect.section {"clear":true}`): they color the model.
- `screenshot {"source":"model","view":"<view>","width":960,"height":600,"grid":false,"path":"<absolute path>/parts/<name>/renders/rev-<N>/<stage>-<view>.png"}`, N = current revision (skill `cad-revision`).
- Always pass `"source":"model"`: with the app connected, leaving it out captures the whole window. Note that `view` also turns the user's camera in the app.
- If `path` is refused with "outside the folders this agent may use", the SolidCraft MCP server has no access to the project (see "Configuration" in `CLAUDE.md`). Save to the first allowed folder the error names and `cp` the file into `parts/<name>/renders/rev-<N>/`.
- **Layout:** one folder per revision, `renders/rev-<N>/`, nothing loose in `renders/`. Names are `<stage>-<view>.png`, lowercase, no running number:
  - stage: `concept`, `change-<what>` (kebab-case, e.g. `change-open-top`), `final`;
  - view: `iso`, `front`, `top`, `below`, `back`, `left`, `right`, or `section-<axis><value>` (`section-y15`).
- Re-rendering the same view in a draft revision overwrites the file. A released revision's folder is read-only (`tools/part_rev.py release` locks it): never write there; open a new revision instead.
- `final-iso.png` is required before release; the report links only `renders/rev-<N>/`.
- Look at the image before showing it: the whole part is visible and nothing important is hidden.
- Show it with `SendUserFile` (`display: "render"`) and a one-line caption, in the user's language, saying what to look at.

## When
| Moment | Views | Purpose |
|---|---|---|
| After the base shape | `iso` | **Gate:** approve shape and proportions before details |
| After a major change | `iso` + the view showing the change | show what changed |
| Final | `iso`, `front`, `top`; section if there are internal features | review and report |
| On request | any | — |

## Sections (internals, walls, pockets)
1. `inspect.section {"plane":"XZ","at":<coordinate>}` through the middle of the feature.
2. `screenshot` (the cut face is drawn capped).
3. Remove it: `inspect.section {"clear":true}`.

## Transparency
To show something inside another part, make the outer body see-through (`appearance.assign` with `opacity` < 1), take the render, then restore the appearance.
