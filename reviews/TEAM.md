# Seven-role execution record

**20 December 2026 · Local prototype.** The lead and six separate specialist agents ran in waves with at most four active at once. Agents shared the filesystem. Separation here means distinct assignments, calculations and code paths. This was an internal review by AI agents, with no external laboratory or human sign-off.

| Role | Responsibility and returned evidence |
|---|---|
| Lead | Read the full 19-file packet before implementation, set [rules](PLAN.md), froze [inputs](plan.sha256) and [candidate](candidate.sha256), ran HDL tools, recalculated results from retained logs, investigated architecture, power and per-job supervision, integrated the [decision](FINAL.md). |
| Research | Audited primary literature, contradictory findings and product precedents in [Evidence](EVIDENCE.md). A late read-only review identified the hidden FIFO wait and forecast limitation. |
| Physics and Materials | Rebuilt 36 thermal rows, six rail sums and analytical transient solutions before inspecting simulation output. Compared devices, interconnects and cooling in [Physics](PHYSICS.md). Later checked exploratory results using [independent arithmetic](physics/extension.md). |
| Engineering | Implemented both controller representations, trace generator, five policies, power, thermal, plots and CLI. Fixed partial-service accounting after a test failure. Produced the [RTL](../rtl/d15_admit.sv) after controller tests and first development replay. See [implementation](../docs/IMPLEMENTATION.md). |
| Testing | Derived independent feasibility checks before inspecting implementation, ran software tests and two mutations, wrote the testbench and formal harness and repeated Icarus. See [Tests](TESTS.md). Also reconstructed [job delays](JOB-TEST.md) independently by credit ordinals. |
| Validation | Precommitted [seeds](../validation/seeds.json) and [trace hashes](../validation/traces.json) and alone executed held-out comparisons. Rebuilt service and metrics from raw logs and reproduced the comparison in [four clean passes](VALIDATION.md). |
| Critique | Registered failure mechanisms and [a minimal fixture](challenges/overprediction.csv) before results. Replayed adverse conditions, challenged energy boundaries and recomputed all paired decisions from validation summaries in [Critique](CRITIQUE.md). |

## Order and independence

1. Engineering prepared the API and deterministic generator. Validation defined the protocol and first froze seeds, then trace digests. Critique filed its initial objections concurrently. Testing derived the independent model. Physics checked bounds separately. The lead froze the plan and verified every input hash before permitting comparisons.
2. Testing passed the controller checks. Engineering ran seed 42 before writing RTL. Research reviewed the literature as a slot became available. Testing reported a fractional logging bug, Engineering corrected it and Testing reran the regression. The lead ran Icarus, synthesis and the updated bounded check. The first formal attempt had no verdict.
3. The frozen candidate supplied the only scored implementation. Validation compared clean outputs and recomputed metrics. The lead verified the raw archive. Critique challenged fixed-share, floor-only and task energy. The novel power guard and alternative cache experiments are separate development probes.
4. Research identified a queue-versus-job reporting issue during final review. The lead added an external monitor without changing grants or the historical record. Testing independently confirmed the discrepancy and Validation qualified its original conclusion. The lead withheld an overall pass.

No evidence of a real laptop, hardware implementation beyond RTL, hosted CI execution, public release or legal review is implied. See [decisions and omissions](DECISIONS.md).
