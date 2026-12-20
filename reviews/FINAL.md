# D15-01 decision record

**20 December 2026 · D15-01/replay-1 · Local research prototype**

**Keep the controller as a research baseline. Withhold an overall pass.** The candidate served more background traffic than a rigid 25% share on every primary trace. The deadline term helped some rendering jobs, but a simpler policy matched all mixed-workload outcomes. The frozen candidate also missed individual starvation events, and its forecast could not enforce the modeled rail target.

## Findings by claim

| Claim | Criterion | Observation | Evidence | Reviewer | Verdict | Remaining uncertainty |
|---|---|---|---|---|---|---|
| Controller software implements the contract | Directed, reachable, small-state and seeded agreement | 20/20 vectors, 10,368 small states, 20,000 transitions, two mutations caught | [Tests](TESTS.md), [unit log](../results/checks/unit.log) | Testing, Lead | **Supported** · software | Finite sample and shared slack identity. Independent feasible enumeration mitigates common errors. |
| Raw replay is reproducible and causal on tested paths | Identical clean logs and unchanged prefixes | 75/75 logs matched, 95,425 epochs reconciled, 491 ms prefixes unchanged | [Reproduction](VALIDATION.md), [digests](../results/validation/hashes.csv) | Validation, Lead | **Supported** · simulation | One suffix boundary. Conditional on logged grants and assumed costs. |
| Every starved AI job is reported by the candidate | Alert after 100 consecutive denied ms per pending job | Zero aggregate alerts. Missed 78 primary D15 job alerts, all in render. Separate monitor restored retrospective reporting. | [Independent count](JOB-TEST.md), [alerts](../results/monitor/heldout/alerts.csv) | Research, Testing, Lead | **Contradicted** · event audit | Live supervisor integration still untested. Monitoring does not guarantee fairness. |
| RTL agrees with golden transactions | Compare every registered edge and bounded invariants | 10,325 matches. SAT passed at depth two. 1,651 generic cells. | [Tool results](../results/hdl/README.md), [testbench](../verification/tb_d15_admit.sv) | Testing, Lead | **Supported** · RTL simulation and bounded check | One registered transition in formal. No clock, timing, technology mapping or silicon claim. |
| D15 improves on fixed share within the four numerical limits | ≥10% more AI, ≤1.05× p99, ≤0.005 miss increase, no higher equal-work µJ | 5/5 mixed, 5/5 render. Worst p99 ratio 48/46. All jobs finished. | [Pair ledger](../results/validation/pairs.csv) | Validation, Critique | **Supported** · primary simulation | Small sample. Four metrics alone do not satisfy the separate reporting rule. |
| Benefit survives noisy traffic | Same numerical gates, separately reported | 4/5. Seed 279523 adds one late job out of 60 | [Trace review](VALIDATION.md) | Validation, Lead | **Contradicted** · stress simulation | A one-third-ms difference changes the verdict. |
| Deadline calculation explains the AI gain | Compare floor-only under identical guards | All mixed outcomes tied. Render AI change −0.479% to +0.975%. Misses fell from eight to two. | [Critique](CRITIQUE.md), [comparisons](../results/validation/pairs.csv) | Critique, Lead | **Contradicted** for the mixed gain · simulation | Render benefit exists in specific traces. Incremental circuit cost is unknown. |
| The forecast enforces 15 W in every epoch | Modeled logic + DRAM ≤15,000 µJ per ms | 141 primary window violations and four in drain. Peak 15,835 µJ. Fixed had zero. | [Runs](../results/validation/runs.csv), [rail audit](EXPERIMENTS.md) | Engineering, Validation, Lead | **Contradicted** · simulation | The separate headroom experiment needs verified physical bounds. |
| The physical design can sustain 15 W quietly | 75 °C objective, measured thermal path and matched noise | 3/9 ideal 15 W cases meet 75 °C. At 35 °C intake require R ≤ 8/3 K/W. | [Physics](PHYSICS.md) | Physics, Testing | **Inconclusive** · derived bounds | No measured enclosure, hotspot, fan, power states or noise. |
| Windows integration and application goals | Supported drivers, measured games, Blender and quality-matched inference | Python and RTL tools ran on a Windows host. D15 platform tests absent. | [Evidence](EVIDENCE.md), [original gates](../docs/TEST-PLAN.md) | Research, Lead | **Not run** · hardware and applications | Platform IP, drivers, firmware, runtime support and qualification remain open. |

## What the paired results establish

![Per-seed transfers, misses and energy excursions](../figures/heldout.svg)

Each of five seeds per scenario generated a distinct one-second trace. Every policy saw the same arrivals and supply for that trace. A credit is 65,536 bytes of DRAM traffic. The p99 of 30 or 60 jobs is the maximum. The following are medians of paired changes with observed ranges, not confidence intervals. See the [unrounded values](../results/validation/ranges.csv).

| Scenario | AI service gain vs fixed | p99 ratio | Miss change, percentage points | Energy change including drain |
|---|---:|---:|---:|---:|
| Mixed | +108.36% [106.28, 113.21] | 1.000 [1.000, 1.0435] | 0 [0, 0] | −4.234 J [−4.392, −4.141] |
| Render | +89.77% [85.14, 95.86] | 1.000 [0.9901, 1.000] | −3.33 [−6.67, 0] | −4.673 J [−4.761, −4.202] |
| Noisy stress | +197.64% [180.46, 212.39] | 1.000 [1.000, 1.000] | 0 [−1.67, +1.67] | −5.644 J [−5.743, −5.365] |

**The comparator matters.** Fixed share remains capped even when no foreground work is ready. On all five mixed inputs, floor-only and D15 had identical job completion records. On render seed 267257, jobs f00002 and f00017 finished exactly at their deadlines under D15 and one third of a millisecond late under floor-only. On 40193, floor-only served 1,522 more AI credits and consumed 10,936 µJ less with identical misses and p99. On noisy seed 279523, f00023 finished at 1,201 thirds instead of 1,200 with fixed. That single extra miss exceeded the limit. Both policies still met the p99 criterion.

**A shorter billable interval explains the energy result.** The five mixed D15 windows consumed 63.998 J compared with 54.556 J for fixed. Including drain changed the totals to 65.299 and 86.598 J. Ending each run at completion stops charging background power earlier. On development seed 42, keeping D15 powered until fixed finished reversed the difference to 0.005528 J more. Require both horizons in the next experiment. These are synthetic logic and DRAM totals only.

**The missed reporting requirement changes the decision.** A queue can make progress while a later FIFO job waits. Across 60 active held-out runs, the [supplemental monitor](../results/monitor/README.md) found 777 individual gaps of at least 100 ms. Testing independently obtained the same count from credit ordinals. D15 had zero in mixed, 78 in render and 90 in noisy stress. The candidate's aggregate counters remain recorded as observed. The correction reports historical waits without changing the frozen pass criteria or reranking policies.

**Heat and memory changes can dominate policy changes.** In development, narrowing the bus to 64 bits raised D15 mixed misses from zero to 58/60. Hot restart left 460,000 credits after the full drain. At 35 °C and 4 K/W, the one-node model permits only 10 W for 75 °C. Switching from a pipe to a vapor chamber still requires matched thickness, intake and noise tests. Silicon FinFET remains a conceptual reference. Evaluate nanosheets, narrow Ru interconnects, 2D channels, thermal interfaces and graphite against the [specific disqualifying tests](PHYSICS.md). No fabrication process or supplier is selected.

## Next decision

1. Integrate the per-job supervisor and require independently checked threshold crossings. Use staged foreground releases, bounded in-flight requests and finer service intervals. Model both delayed sensing and delayed actuation.
2. Compare fixed, fixed with idle reclaim, floor-only and D15 under the same independently justified power bound. The [exploratory ceiling](EXPERIMENTS.md) removed modeled excursions in 24 guarded development runs, but mixed D15 lost 47,035 credits in the window and took 52 ms longer. Do not count this as confirmation.
3. Reserve fresh seeds and report equal-work and common-time energy. Pursue the deadline term only if the render advantage survives, foreground latency and fairness hold, and added hardware is justified. Measure the cooling assembly and memory traffic before proposing a higher sustained limit or more compute.

The [team record](TEAM.md), [exception log](DECISIONS.md) and [research inventory](INVENTORY.md) document the remaining boundaries. The [raw validation logs](../results/validation/D15-raw-logs.zip) accompany the public research snapshot.
