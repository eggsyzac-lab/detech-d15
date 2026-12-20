# D15-02 adversarial review plan

Recorded before viewing D15-02 comparisons. These are prospective tests and arithmetic witnesses. No pass is asserted. Keep held-out inputs for Validation. Use separate development traces for challenges. Do not revise the primary criteria from these tests.

## 1. Enforcing the rail budget · critical

Reconstruct energy from actual work, idle and leakage at every enforcement interval, including drain. Report the worst excess, number of violations and total excess alongside the average. Check cap equality, one unit over, no queued AI, invalid samples, delayed sensing, work already in flight and a late foreground burst immediately after an idle prediction. Change future supply and arrivals without changing the prefix. An admitted request must not see those changes early.

**Witness.** At a 15,000 µJ budget with 5,500 µJ background, 1,187 AI credits at 8 µJ and one newly served foreground credit at 5 µJ cost 15,001 µJ. Reject a proof based solely on predicted demand. An assumed physical capacity bound must cover every actual slice, including recovery and drain. Test a background load above cap with zero optional service. Classify it as an unavoidable base excess under the available controls, preserve the raw violation, and identify the missing control. Distinguish a millisecond energy limit from instantaneous power.

## 2. Fairness versus useful progress · critical

Independently reassemble service by job ID, including later FIFO arrivals. A grant, queue movement or other job's progress cannot reset a wait. Test 99, 100 and 101 completed milliseconds of denial, a second drought after service, and unfinished jobs at the cutoff. Check simultaneous arrivals, unequal sizes, a large head blocking a small follower and overload. Separate inability to serve from the accuracy of reporting.

**Witness.** A 20,000-credit job served one credit at the end of every 99th millisecond gets ten credits in one second and completes 0.05% of its demand. Its wait alarm can remain silent. Recount jobs finished inside the window, per-job served fraction, time to first service, longest gap, completion latency, residual credits and total delivered traffic. Report the slowest job and censored jobs separately. A reduction in alarms alone cannot establish fair completion. Compare the same allocator across policies to isolate its contribution.

## 3. Does the new policy add value? · high

Pair identical demands, quality, deadlines, release times, supply, initial thermal state, enforcement limits and overhead. Require a foreground-first policy able to use residual capacity, a fixed share with idle reclaim and the original D15. Separate the historical design from a matched comparison that changes only the scheduling term. Account explicitly for different prediction, per-job arbitration or safety treatment. Distinguish foreground-only from foreground-first plus AI.

Test a long idle foreground interval followed by a late burst, and a saturated interval with no spare capacity. Count actual divergence from each competitor. Check for a simpler policy matching throughput, completion, p99, misses, energy and starvation on each seed. An isolated advantage against rigid partitioning cannot establish incremental value. Report meaningful losses even if the aggregate looks favorable.

## 4. Heat, blocked service and conservation · high

Pair warm restarts above thermal inhibit with a cooler recovery trace. Track junction and spreader states, delayed sensor readings, hysteresis, blocked grants, actual service and releases. Compare a continuous supply outage longer than 100 ms with intermittent single-credit openings. Preserve every pending job and age through the outage. Record wall-time waits even when reporting additional opportunity-adjusted waits. Never demand positive service under zero capacity or override thermal protection to clear an alarm.

Charge the complete queues through drain and replay to a common end time, retaining idle draw. Reconcile each client's arrivals with service plus residuals. Incomplete work cannot establish a same-work energy win. Test whether modeled savings disappear when the earlier finisher stays powered. Short clean runs leave steady thermal behavior, leakage, acoustic limits and hardware attainability unresolved.
