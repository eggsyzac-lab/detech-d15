# Independent job starvation check

**Contradicted · retrospective simulation audit, 20 December 2026.** The frozen queue monitor missed individual jobs waiting 100 consecutive full milliseconds without a transfer. Across 60 active held-out runs the raw logs contained 777 such streaks and zero aggregate queue alerts. D15 accounted for 78 of these in the primary render tests and 90 in the noisy stress tests. All ten primary numerical comparisons can still pass while this separate reporting requirement fails.

## Counts and longest waits

Each entry gives **streaks / maximum consecutive unserved ms**, across five seeds per scenario. Drain is included. The foreground-only control has no optional jobs.

| Synthetic workload | Fixed | Greedy | Floor | D15 |
|---|---:|---:|---:|---:|
| Mixed | 89 / 797 | 0 / 66 | 0 / 88 | 0 / 88 |
| Render | 93 / 1,000 | 77 / 413 | 76 / 419 | 78 / 414 |
| Noisy | 95 / 1,261 | 89 / 564 | 90 / 565 | 90 / 565 |
| Development mixed, seed 42 only | 17 / 754 | 0 / 23 | 0 / 27 | 0 / 27 |

A [development job](../results/mixed/jobs.csv) illustrates the issue. Under fixed share, `a00003` arrived at 150 ms. The first credit landed in epoch 293. It waited through epochs 150–292 inclusive, or 143 full ms. Its alert fell at the end of epoch 249. The last credit landed in epoch 401. Other jobs receiving [aggregate service](../results/mixed/events.csv) kept the queue monitor from flagging the wait. D15 served the same job in epoch 150 and had a longest gap of 2 ms for this job.

## Independent method and reproduction

The [checker](../verification/job_check.py) maps each FIFO job to an interval of credit ordinals. Binary searches against cumulative actual service find the first and last epochs touching each interval. The checker verifies arrival and completion bounds and total credits, then counts all full epochs before first service and between positive transfers. Waiting behind an earlier FIFO job counts. Every uninterrupted gap of at least 100 epochs contributes one alert, irrespective of duration. All inspected AI jobs arrived on integer milliseconds and completed. The checker rejects other cases.

I ran `python -B verification/job_check.py ../../work/vraw/a` on the saved first validation pass and development CSVs. No new policy runs or edits to the frozen candidate were made for this check. To apply it after the [reproduction procedure](VALIDATION.md) with retained raw logs, use `python -B verification/job_check.py ../validation-raw/a`. The command also prints individual counts in [seed order](../validation/seeds.json).

These offline observations do not establish timely delivery of live alerts. A future implementation should track the age since release or last actual transfer for every pending job, emit once per crossing, reset only on service or termination, and preserve all fault and thermal guards.
