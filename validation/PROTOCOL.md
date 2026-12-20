# Independent replay protocol

Frozen before the first policy comparison, 20 December 2026. The experimental
unit is a whole input trace. [The seed list](seeds.json) has five disjoint
seeds for each stochastic case. Its SHA-256 over LF bytes is
`ce2111c4d56f5a5e672b85ff24e1bb6dc920ee5e98417770057a1b58d9eae5b7`.
Keep these cases out of development. Record hashes of complete exogenous
traces before comparing policies. A change to an input invalidates its pair.

## Frozen decision

Use the lead's [experiment plan](../reviews/PLAN.md) for workload versions,
windows and scenario status. For each trace compare D15 with fixed 25%,
retaining the three controls. Pair all policies by hash, including initial
conditions. Use integer comparisons and exact fractions throughout the gate.

| Gate | Required in each primary pair |
|---|---|
| Eligibility | Both finished identical foreground and optional work by cutoff, with a positive fixed-share service baseline and usable foreground sample |
| Optional service | 10 × D15 credits actually served in the window ≥ 11 × fixed credits |
| Foreground p99 | 20 × D15 p99 ≤ 21 × fixed p99 |
| Miss fraction | D15 fraction minus fixed fraction ≤ 1/200 |
| Equal-work energy | D15 total µJ ≤ fixed total µJ through each run's drain |
| Correctness | Safety tests passed and no unreported starvation |

If either policy leaves outstanding work, report requests, completions and
residuals. Suppress relative gains for ineligible cases. A control that never
serves optional demand cannot be an equal-work energy comparator. A single
required pair failing any gate precludes a general pass. Keep individual
failures and show medians and min–max across eligible pairs by scenario.
With five seeds per scenario, these are descriptive ranges. The frames in
a replay share history and are dependent.

## Replay audit

1. Start twice from clean source-only temporary directories without prior
   results or caches. Record runtime, source digests, commands and input
   hashes. Compare stable output bytes across runs. A discrepancy blocks
   reproducibility until explained. Retain per-run hashes and a route to
   regenerate the events offline.
2. Recompute using raw work and energy events, without importing the producer's
   metrics. Count actual optional service before the fixed boundary, never
   granted credits or subsequent drain. Sum all rail energy including idle
   and drain. Check capacity, conservation and elapsed time. Recount consecutive
   backlogged epochs with zero service and flag each run reaching 100 ms.
3. Use every foreground job released in the window. Track its absolute
   deadline, count a late or unfinished job once and include completions
   during drain. Sort completion minus release times, retaining exact phase.
   Take the one-based rank ceil(99 × count / 100). With an unfinished job a
   completed-only quantile cannot qualify the comparison. Check against
   production summaries, disclosing any numerical tolerance.
4. Change only a strict suffix of a generated trace. Verify the suffix changed
   and check every preceding decision against an unchanged replay. This can
   detect leakage on the exercised paths only.
5. Retain frozen failures. If held-out observations motivate retuning, label
   old cases exploratory and reserve new seeds before claiming confirmation.
   An implementation correction needs a fresh candidate hash and affected
   tests and replay checks rerun.
