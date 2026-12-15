---
name: cad-fdm
description: Design rules for FDM 3D printing (DfAM) - wall thickness, clearances, overhangs, bridges, orientation, holes, screws in plastic, heat-set inserts, snap fits and text - and the SolidCraft checks that verify them. Use when specifying, modeling or reviewing any part that will be printed.
---

# Design for FDM

The numbers live in `catalog/fdm-design.yaml`. They are **generic** (standard 0.4 mm nozzle, 0.2 mm layer) because the operator picks the printer. That is why every clearance is a named **parameter**.

## Orientation (decide it before modeling details)
- Layers are the weak point: a part is roughly 2–4× weaker pulled *across* layers. Orient so bending and tension loads lie **in the layer plane**.
- Put the largest flat face on the bed; keep visible or critical faces off supports.
- Precision holes: prefer vertical (Z axis), which print round. Horizontal holes come out oval at the top.
- Mark the print face: `body.print_face {"body":..., "point":[...]}`.

## Geometry
- **Walls**: ≥ `wall_min` (0.8 mm). Structural walls ≥ `wall_structural` (1.6–2.4 mm). Use multiples of 0.4 mm.
- **Overhangs**: ≤ 45° from vertical without support. Beyond that, redesign: a 45° chamfer instead of the overhang, or a teardrop hole.
- **Bridges**: horizontal spans up to ~10 mm without support.
- **Horizontal holes** > 6 mm Ø: teardrop or flat roof so they need no support.
- **Bottom edge**: 0.4–0.5 mm chamfer on edges touching the bed (compensates elephant's foot). No fillet on the bottom edge, since it makes an overhang; fillets are fine on top and on vertical edges.
- **Inside corners** of loaded parts: fillet ≥ 1 mm to avoid stress concentration.
- **Ribs**: thickness 0.5–0.8 × wall, height ≤ 3 × wall.
- **Text**: height ≥ 5 mm, embossed or engraved 0.4–0.6 mm (a layer multiple). Best on vertical or top faces.

## Fits and clearances (per side or on Ø, as the catalog says)
- Loose, sliding and snug sliding fits: the `clearances.*` values in the catalog.
- Print-in-place (moving parts printed together): ≥ 0.3–0.5 mm.
- Press fit of bearings and metal shafts: nominal Ø + `bearing_press` from the catalog, as a parameter, with a note telling the operator to tune it with a test print.

## Screws in plastic (`catalog/fasteners.yaml`, `catalog/inserts.yaml`)
- **Printed threads**: only ≥ M8 and on parts without repeated load. Otherwise:
  - **Heat-set insert**: best when the part will be taken apart; leave ≥ 2 mm wall around it.
  - **Self-tapping into plastic**: pilot Ø from the catalog, for few assembly cycles.
  - **Captive nut**: hex pocket at across-flats + clearance.
- Through hole: `clearance_fdm` Ø from the catalog (already compensates for FDM holes printing undersize).
- **In SolidCraft use `solid.hole` with `clearance`**: `{"position":[...], "clearance":"M3", "fit":"normal", "head":"ISO 4762"}` makes the ISO 273 through hole (M3 → 3.4) and the counterbore (head Ø + 2×0.5, depth head height + 0.5). Verified: M3 → Ø3.4 with a 6.5 × 3.5 counterbore.
- **`bridge` (bridging layers) only when the counterbore faces the bed** (the part prints counterbore-down). With the counterbore on top it leaves ~0.01 mm slivers that the thickness check catches. With `bridge`, `inspect.holes` reports the counterbore depth plus the bridge.
- Wall around a screw ≥ 1.5 × d.

## Snap fits
- Cantilever arm, bending in the layer plane.
- Design strain ≤ the material's (`catalog/materials.yaml`, `snap_strain`). Maximum deflection of a rectangular-section arm: `y = ε·L² / (1.5·t)` (L = length, t = thickness in the bending direction).
- Fillet at the arm root ≥ 0.5·t.

## FDM checks that always go in the spec
| Check | Command | Criterion |
|---|---|---|
| Minimum thickness | `inspect.thickness {"min":"0.8 mm"}` | `thinnest.thickness` ≥ `wall_min` |
| Overhangs | `inspect.overhang.report {"angle":45, "direction":"Z"}` in the print orientation | no unjustified area (or support accepted in the brief) |
| Print face | `body.print_faces` | `all_set: true` |
| Size | `measure {"summary":true}` | warning if it exceeds `reference_envelope` |

Note: `inspect.overhang.report` measures against `direction` (+Z by default) in the model's current position. If the part was modeled in another orientation, pass as `direction` the print face's normal **reversed** (the printing "up" direction).
