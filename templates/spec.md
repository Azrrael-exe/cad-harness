# Spec: <part name>

Revision: rev. <N> · Status: draft | confirmed · Brief: `brief.md` · Log: `CHANGELOG.md`

## Parameters
| Name | Expression | Value | Comment |
|---|---|---|---|
| | | | |

## Modeling strategy
- Origin and symmetry:
- Stages (one batch each):
  1. Base shape →
  2. Fillets / shell →
  3. Holes, cuts, patterns →
- Recommended print orientation (face on the bed) and why:

## Checks
Expected values are computed from the brief and the catalogs, **not** read from the model.

| # | Check | Command | Expected | Tolerance |
|---|---|---|---|---|
| 1 | Envelope | `measure {"summary":true}` | bbox | ±0.05 mm |
| 2 | Bodies | `measure` | n bodies, `closed: true` | exact |
| 3 | Minimum thickness | `inspect.thickness` | ≥ | — |
| 4 | Overhangs | `inspect.overhang.report {"angle":45}` | no unjustified area | — |
| 5 | Holes | `inspect.holes` | Ø, position, through | ±0.05 mm |
| 6 | Print face | `body.print_faces` | `all_set: true` | — |
| 7 | Parametric | `inspect.parameter_sweep` / `check_parameters` | rebuilds without errors | — |
| 8 | Healthy timeline | `inspect_design` | no feature in error | — |
