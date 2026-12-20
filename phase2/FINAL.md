# DETECH D15-02 · Dispatch and job progress

**20 December 2026 · Retain the shared budget and test the rolling allocator further.** In synthetic replays, checking actual transfers before issue eliminated the aligned 1 ms overruns under nominal costs. Tracking each AI job eliminated 100 ms zero-service gaps on all 20 comparison traces. The initial allocator still missed the stronger service target under noisy demand. A separate correction passed twelve fresh tests and all twenty regressions. Physical power limits and battery savings remain open.

[Evaluation plan](PLAN.md) · [Source lock](candidate.sha256) · [Independent validation](validation/VALIDATION.md) · [Critique](critique/README.md) · [Raw replays](../results/phase2/validation/D15-02-raw.zip) · [Reproduction](RUN.md)

## Primary comparison

Each column sums the **same ten fresh synthetic inputs**, five mixed and five render. Every request finished with drain. Each active window lasts one second. The percentage change is computed from sums, so it differs from the median per-trace change. These counters measure traffic. Token rates and application speed remain unmeasured.

| Outcome | D15-01 | D15-02 |
|---|---:|---:|
| Aligned 1 ms intervals above 15,000 µJ | 149 | 0 |
| AI job gaps of at least 100 ms, including drain | 85 | 0 |
| Longest AI gap | 393⅓ ms | 41 ms |
| Foreground frames missing deadline out of 450 | 3 | 0 |
| First-second AI credits, 64 KiB each | 3,946,593 | 4,015,773 |
| AI jobs completed within the window out of 200 | 162 | 167 |
| Total drain time | 651 ms | 591 ms |
| Energy during the ten active windows | 126.928324 J | 127.483313 J |
| AI credits per modeled rail joule in those windows | 31,093 | 31,500 |
| Total energy through completion | 136.646130 J | 136.317499 J |
| Total energy through 3 s per run at 5.5 W idle | 243.065630 J | 243.066999 J |

[Trace-level data](../results/phase2/validation/runs.csv) · [Paired comparisons](../results/phase2/validation/pairs.csv) · [Medians and ranges](../results/phase2/validation/ranges.csv) · [AI job records](../results/phase2/validation/ai_jobs.csv)

![Longest individual AI gaps, AI credits and energy changes on all primary traces](../figures/d15-02.svg)

**Interpretation.** Aggregate first-second AI traffic rose 1.75% and AI credits per total rail joule rose 1.31% while more jobs finished. This efficiency ratio also charges the foreground and fixed loads. Work completed with 0.329 J less modeled energy in aggregate, down 0.24%. Finishing sooner removed 60 ms of background charges. At the common 3 s horizon that saving reversed to a 1.369 mJ total penalty. Two mixed traces exceeded D15-01 by 25 and 43 µJ even through completion, so the strict upgrade criterion passed **8/10**. Against guarded fixed 25% the four performance gates passed **10/10**. The common-time result precludes a general energy-saving claim.

**Choice of scheduler.** Foreground priority was faster at the foreground p99 on all ten pairs and matched or beat all four principal outcomes on four of five mixed traces. D15-02 had lower AI completion p99 on all ten. Priority and D15-02 both met every primary foreground deadline. The [counterexamples](critique/README.md) include a case where reserving AI service before a surprise outage costs one frame. Keep foreground priority as a simpler option when foreground latency dominates. No single winner is justified.

## How the failures were addressed

1. **Power.** D15-01 admitted AI from predicted foreground demand, leaving a late transfer free to overspend. The [dispatch guard](rtl/README.md) deducts both actual transfers from remaining room, three times per ms. The new control point can stall foreground service. It requires accurate costs, current headroom and immediate issue control. An infeasible idle load is logged as an overrun with no transfers.
2. **Invisible waits.** [Per-job clocks](ENGINE.md) age every pending job, including jobs behind a busy head. Only service resets the gap. A second clock checks cumulative 64-credit progress. Under identical issue counts, strict FIFO had 72 long render gaps versus zero for the new allocator. Active guards always take precedence.
3. **Partial progress.** Zero alarms hid 37 overlapping windows with fewer than 64 credits on three noisy traces. A [constructed opening](critique/README.md) split into 42, 43 and 43 credits showed why. The first job took 85 while the next got only 43. The [rolling extension](extension/ROLLING.md) remembers the last 64 credit timestamps per job and restores the oldest outstanding credits first. Its split is 64 and 64 at the same cost. It consumes exactly the original AI budget for each slice. The full extension is available through `--policy rolling`.
4. **Independent follow-up.** [Twelve fresh pairs](extension/PLAN.md) had 542 deficient windows under the original allocation and zero under the extension. The extension cleared all 37 in the earlier twenty as regressions. All 32 paired logs matched the [independent audit](extension/audit.py). The count of jobs finishing inside the window stayed equal on every trace. Worst completion time per trace never increased. Worst time to first service increased 7 ms on fresh noisy seed 2182373 and ⅓ ms on regression seed 1054129. [Every follow-up result](../results/phase2/rolling.csv) includes a digest of the ordered allocations. Windows overlap and vary in number as jobs finish. No additional logic energy is included.

## Original failures and remaining limits

* Replaying the [original archived inputs](../results/phase2/regression.csv) reproduced all 145 primary over-budget intervals and all 78 original whole-millisecond starvation episodes. D15-02 reduced both to zero, and original primary foreground misses fell from two to zero. These are known regression tests. The fresh legacy results above use different inputs and third-millisecond attribution.
* Across all 20 fresh comparison traces D15-01 exceeded the cap 314 times. D15-02 had no aligned excesses, yet missed 114 of 300 noisy frames. The staged split-release case incurred no candidate misses. In a hot lockout 460,000 AI credits remained pending and 20 job alerts fired. Service cannot be guaranteed during a guard or capacity outage.
* **The limit is aligned.** A development example consumed 16,200.67 µJ in a moving millisecond under uniformly spread background energy. A 1% uplift in transfer prices introduced 974 over-budget ms in 12,000 development ms at 15 W. A [1,200 µJ reserve](physics/README.md) covered the specific combined perturbation but cut 12 W render service by 129,734 credits and raised misses from zero to five. A real implementation needs measured uncertainty, in-flight accounting, and a separate instantaneous current limit. The [Linux power capping documentation](https://docs.kernel.org/power/powercap/powercap.html) illustrates the instrumentation issue with RAPL energy counters and no instantaneous power reading.
* The [idle shutoff sensitivity](physics/idle.md) tests the same hypothetical 4 W post-drain state on both designs after 10 ms of quiet, with 1 mJ transition cost. On the 15 archived inputs the median 188 µJ penalty at 5.5 W became a 14.861 mJ benefit. The assumed auxiliary shutdown, wake costs and leakage require measurements.

**Next decision.** Measure issue latency, peak current, energy per transfer and post-drain draw on an instrumented memory path. Price the per-credit history and arbitration in hardware before choosing it over the simpler priority policy. Repeat with long, bursty workloads and independently recorded power. The [research review](RESEARCH.md) explains which precedents apply. No device was fabricated or measured.
