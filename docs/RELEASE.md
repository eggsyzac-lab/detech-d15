# Public release preparation

**Suggested repository name** — `detech-d15`. Suggested description — “Research blueprint for a power-limited Windows laptop SoC and a deadline-aware background AI controller.” Keep a private local copy until the owner decides to publish.

## Before a first push

- Decide the public repository, owner attribution, license scope for original documentation/figures, software and future hardware files, and whether to disclose the design publicly. If commercial protection matters, get appropriate IP advice before disclosure. The references here are a technical literature review. There is no patent search or novelty opinion.
- Read every public file. Exclude local paths, tokens, device identifiers, private data, proprietary cores, foundry decks, models and assets without distribution rights. Link to primary sources. Preserve required third-party notices if dependencies are added. Use GitHub's licensing guidance [E4].
- Review the SVGs, PDF, Markdown and relative links on desktop and mobile. Include the editable source, raw data behind every original numerical result, scripts for generated results and the commands actually run. Disclose any skipped tests or unavailable tools. Do not upload the outer ZIP as the only repository file.
- Once code exists, rerun from a clean checkout without cached build products or downloads. Inspect the diff and all tracked files, scan for secrets and keep CI permissions read-only unless explicitly required. No upload, tagging, remote creation or account changes are part of this blueprint.

## Milestones

| Release | Evidence needed |
|---|---|
| 0.1 | This proposal, interfaces, test fixtures, physics assumptions and citations. |
| 0.2 | Deterministic offline simulator, tests, sensitivity sweep, reproducible comparison and negative results. |
| 0.3 | Controller RTL, bit-exact simulation, assertions and synthesis logs where tools are available. |
| 0.4 | Optional FPGA replay or isolated compute tile, measured energy and a documented host interface. |
| Research extension | Licensed IP feasibility, physical design, qualified package, Windows driver and application roadmap. No release date promised. |

## Suggested first issue

**Can a fixed 25% AI share beat the deadline controller?** Reproduce the 20 directed vectors, add a causal bandwidth model and compare the same mixed workload under both policies. Report the failure cases before adding GPU or CPU complexity.
