# D15-02 independent reproduction protocol

Validation froze this procedure before inspecting any D15-02 comparison.
The lead's preregistered plan determines policy eligibility, common horizon,
workload classification and performance gates. This audit adds checks for
evidence integrity. It cannot change the thresholds after outcomes are known.

## Inputs and isolation

Use five fresh seeds per scenario, 20 total, from [seeds.json](seeds.json).
The LF SHA-256 is
`84c906af525603af606adb5ef76de1ce328a0c54f1100ab7fabfe0c8131a4937`.
Check for overlap with D15-01 held-out inputs. Do not tune on these traces.
Commit SHA-256 hashes of each entire synthetic input before comparison,
including all future arrivals, configuration, supply and initial conditions.
Verify each digest again before replay. Use canonical UTF-8 JSON with sorted
keys, compact separators and one final LF. A modified generator is acceptable
only if the frozen inputs regenerate byte for byte.

Run the frozen candidate twice in source-only temporary directories with no
prior results, dependencies or caches. Record source identity, OS and tools.
Pair policies by input digest. Keep raw events, allocations, final job
records and producer summaries regenerable with per-run hashes. A mismatch
in stable logs blocks a reproducibility claim. Changing thresholds, tuning
or designing a replacement using these data requires new test inputs.

## Independent audit of each replay

Recompute metrics in a reader separate from the simulation process, without
importing producer metrics. Check every log, retaining failed traces and seeds.

1. Check the clock, releases, no anticipatory transfers, unique IDs, service
   versus grants and available supply, consumed energy and remaining balances.
   Conserve credits per client and per job. Reconcile actual subslot allocations
   with epoch service, including partial epochs, guards and zero service.
2. Reconstruct each job's first service, finish, delivered fraction and
   residuals. Count each missed foreground deadline exactly once, including
   unfinished foreground at cutoff. Group by absolute deadline. Use the
   earliest release and latest completion of all parts of a frame. Equality
   at the deadline is on time.
   For foreground latency use nearest rank ceil(0.99 × completed count)
   on completion minus release, including drain. Count actual AI credits and
   completions in the measurement interval separately from post-window work.
3. For each pending AI job track consecutive thirds of a millisecond without
   service from release. Independently recount each crossing of 300 denied
   thirds. Count separate weak-progress gaps until the next cumulative
   64-credit milestone or completion. Exclude a subslot ending the gap.
   Check alerts by job and timestamp, including during drain and periods of
   thermal or supply lockout. Check the longest gap, time to first service
   and unfinished jobs. A queue alert cannot establish individual fairness.
4. Integrate actual modeled energy from the static terms and realized
   service, including idle, leakage and drain. Separate window, equal-work
   and common-horizon totals. Extend earlier finishes analytically to
   3,000 ms at an assumed idle cost of 5,500 µJ/ms. Check all simulated epochs against the cap, including
   idle periods and unavoidable excess when the base alone is too large.
   Record count, maximum and cumulative excess independently of grants.
5. Perturb a strict suffix of the supply and job sizes. Verify the mutation
   and check earlier decisions and transfers against the original prefix.
   Treat any change before the altered input becomes observable as a failure.
   This experiment can only test the exercised cases.

## Interpretation

Publish actual paired results and failures, including missed alerts. Suppress
relative gains for an incomplete workload, mismatched work or zero service
baseline. Use exact integer or rational gate comparisons before display
rounding. Report by seed and scenario with median and range. Treat a trace
as a single sample, with dependent jobs inside it. The frozen historical
implementation has a different energy and alert boundary. Label it separately
from matched ablations. A passing simulation cannot establish rail behavior
on physical hardware or a long-run thermal equilibrium.
