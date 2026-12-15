---
name: cad-intake
description: Interview the user to gather the requirements of a part to design (function, interfaces, loads, environment, constraints) and produce parts/<name>/brief.md. Use when starting a new part or when a brief is incomplete.
---

# Intake → brief

Goal: turn a vague idea into a **measurable** brief. The critical dimensions are the interfaces: without real measurements there is no design.

## How to ask
- Ask in the **user's language**; write the brief in English.
- Before asking, extract everything the user already gave (text, photos, measurements, files). Never ask for what you already know.
- **Short rounds**: 3–4 questions per round with `AskUserQuestion`, with concrete options when they exist; free-text questions only for dimensions.
- **Round 1, common block** (always): function and part type; what it touches or joins; load and environment; constraints (maximum size, appearance).
- **Round 2, type block**: use `reference/questions-by-type.md`.
- **Round 3, dimensions**: ask for the real dimensions of every interface and how they were obtained (caliper, datasheet, photo with scale). Offer help on what to measure and where.
- At most 3 rounds. Anything still unanswered gets a reasonable default marked `[ASSUMPTION]`, with where it comes from.
- **Do not ask about the printer**, layer height or infill: the operator decides those. Ask about material only when the function requires it (heat > 50 °C, outdoor/UV, flexibility, food contact), and then recommend one from `catalog/materials.yaml`.

## Output
1. Write `parts/<name>/brief.md` from `templates/brief.md`.
2. Give the user a 5–8 line summary: function, interfaces with dimensions, assumptions and open questions.
3. **Gate:** ask whether they confirm the brief. On confirmation set `Status: confirmed`.

## Red flags
- An interface without a real dimension → not confirmable; measure it or mark it `[ASSUMPTION]` with the risk stated.
- "It must be very strong" → ask for an order of magnitude (a 200 g object hangs from it, or a person leans on it?).
- Printed thread below M8 → propose a heat-set insert or a self-tapping screw.
- Food contact → warn that no FDM part is food-safe because of the gaps between layers, whatever the material.
