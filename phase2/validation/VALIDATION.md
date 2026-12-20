# Independent D15-02 replay

**Synthetic simulation · 20 December 2026.** D15-02 met the four numerical
criteria against guarded fixed share on all ten primary traces. It passed
the stricter comparison with the original D15 on eight. Two mixed cases
exceeded the original's energy by 25 and 43 µJ. All primary D15-02 cases
met the dispatch energy and individual service requirements. Three noisy
stress inputs exposed a gap between the alarms and the rolling service test.

## Findings

| Claim | Test and observation | Verdict |
|---|---|---|
| Repeatable logs | 180 paired logs matched byte for byte, covering 212,061 ms per pass. All requested jobs finished in each assigned workload | Supported · [digests](../../results/phase2/validation/hashes.csv) |
| Earlier decisions unchanged by future inputs | All 180 paired tests preserved 541 epochs, including all dispatch slices where available | Supported on these prefixes · [harness](replay.py) |
| Accounting and alerts | 570,399 new-engine slices reconciled. Exactly 163 job and 163 weak alerts matched their expected IDs and times across all new policies | Supported · [audit](audit.py) |
| 15,000 µJ per simulated ms | All eight new policies, including the candidate, had zero excess. Historical D15 exceeded the limit 314 times across 20 traces. Its excess totaled 147,200 µJ and peaked at 835 µJ above budget | Supported for new policies under stated assumptions · [runs](../../results/phase2/validation/runs.csv) |
| Job progress | No candidate droughts, weak alerts or rolling failures on mixed and render. Noisy had 37 rolling failures despite zero alarms | Supported on primary, contradicted as a general guarantee · [jobs](../../results/phase2/validation/ai_jobs.csv) |
| Four performance gates against fixed | 5/5 mixed, 5/5 render, 5/5 noisy and 5/5 staged | Supported · [paired outcomes](../../results/phase2/validation/pairs.csv) |
| No regression against historical D15 on every primary trace | 3/5 mixed, 5/5 render. Two energy failures | Contradicted · [paired outcomes](../../results/phase2/validation/pairs.csv) |
| Energy advantage survives a shared three-second horizon | Candidate consumes more on all ten primary traces against both fixed and historical D15 when idle costs 5,500 µJ/ms | Contradicted in this sensitivity · [ranges](../../results/phase2/validation/ranges.csv) |

## What changed

Each cell shows the paired median [minimum, maximum] across five traces.
AI means transferred credits during the first second. Ratios use the named
comparator as denominator. Energy differences are candidate minus comparator.
The [full ranges](../../results/phase2/validation/ranges.csv) include all
comparators, AI completion and latency changes, misses and stress scenarios.

| Scenario and baseline | AI gain (%) | Foreground p99 ratio | Energy to finish (µJ) | Three-second energy (µJ) |
|---|---:|---:|---:|---:|
| Mixed / fixed | 121.76 [114.00, 128.17] | 0.938 [0.917, 0.938] | −4,435,817 [−4,682,308, −4,178,522] | +13,683 [+12,478, +14,692] |
| Render / fixed | 100.63 [94.15, 115.20] | 0.950 [0.950, 0.960] | −4,530,221 [−4,645,436, −4,371,343] | +12,567 [+12,006, +13,064] |
| Mixed / historical | 0.017 [0, 4.409] | 0.918 [0.917, 0.938] | −5,430 [−87,670, +43] | +62 [+25, +330] |
| Render / historical | 3.106 [2.368, 3.925] | 0.960 [0.950, 0.960] | −43,825 [−54,813, −38,330] | +175 [+129, +187] |

### Failed upgrade tests

Mixed seed **725243** delivered 466,343 AI credits with both designs.
Foreground p99 improved from 48 to 45 thirds of a millisecond. Energy rose
25 µJ. Seed **902479** delivered 460,609 credits on both designs. Its p99
fell from 48 to 44 thirds, and energy rose 43 µJ. Both completed all 20
AI jobs by 1,000 ms, and neither design missed a foreground deadline in
these cases. The frozen rule permits no energy increase. These small
differences establish numerical failures only. Their physical significance
is unknown given uncalibrated energy costs and rounded leakage.

Across all primary traces the candidate completed 98 mixed and 69 render
AI jobs by the window end, compared with 95 and 67 for historical D15 and
40 and 32 for fixed. Against historical D15, median AI p99 fell by 16
thirds for mixed and 36 thirds for render. The candidate missed zero
primary foreground deadlines. Historical missed three, fixed missed seven.

**Why the energy sign flips.** Relative to fixed, the candidate finishes
the same work sooner and stops paying the idle-inclusive rail cost earlier.
Adding the same assumed cost per remaining millisecond largely removes
that time advantage. The three-second calculation adds a constant tail
without evolving thermal states. The sign depends on this assumption.

### Simpler controls

Foreground priority lowered p99 by 3–5 thirds compared with D15-02 on
every primary trace and was at least as good on all four numerical metrics
on mixed seeds 1043671, 725243, 898511 and 902479. In render, D15-02
served 1,684,246 AI credits across five windows versus 1,669,188 for
priority. Both finished 69 AI jobs by the window ends and missed zero
foreground deadlines. Fixed share with idle reclaim finished 69 as well,
but missed seven render deadlines. The choice depends on how much added
traffic is worth relative to latency.

The FIFO ablation matched the four primary outcomes on all ten traces,
yet it incurred 72 job droughts during render. Rescue redistributes
service even when aggregate traffic and energy stay equal. A job can
receive only a small portion of its work by the horizon. On mixed seed
518131, job `a00019` received 64 of 24,513 credits by 1,000 ms. It
arrived at 950 ms and finished at 3,100 thirds after the run began.

### A silent rolling-window failure

Noisy seeds **1054129**, **555419** and **861181** had 8, 10 and 19
overlapping candidate intervals below 64 credits, respectively. These are
37 windows across five distinct jobs. Job `a00013` on 1054129 received
as few as 36 credits over 300 thirds. Its longest zero-service and
weak-progress gaps were each 203 thirds. Crossing a cumulative multiple
of 64 resets the weak clock even when the current window supplied only
part of that tranche. Every candidate alarm was consistent with the
specified reset rule, yet these intervals failed the stronger progress
test. Keep this stress result separate from the ten primary traces.

## Reproduction

Tested on Windows 11 10.0.22631 SP0, CPython 3.14.6 AMD64 using only the
standard library. No Linux, hardware or alternate Python build was tested
by Validation. Run from the repository root.

```text
python -B phase2/validation/freeze.py
python -B phase2/validation/replay.py --keep ../phase2-logs
```

The optional `--keep` directory must be new. Omitting it uses temporary
storage. Add `--out PATH` to place the five CSVs in a separate directory.
The seed list and 20 [input hashes](traces.json) were committed before
policy comparisons using `python -B phase2/validation/freeze.py --freeze`
and verified again without the flag. [Candidate manifest](../candidate.sha256)
SHA-256 over LF bytes is
`3b04c081fc2878ef81b1283b184a62214abb29948267c3453d987087e053e713`.
The harness verifies the [protocol manifest](../protocol.sha256) as well.

The first reproduction ran the commands below from this validation
directory. This let the two clean passes run while the reader was written.
The raw logs were also checked with a separate invocation of `collect`
before tabulating pairs.

```text
python -B -c "from replay import *; reproduce(Path('../../../../work/v2raw'))"
python -B -c "from audit import *; from pathlib import Path; audit(Path('../../../../work/v2raw'),Path('../../results/phase2/validation'))"
```

I also ran `python -B phase2/validation/replay.py --out ../../work/v2check`
from the root. Both additional clean passes reproduced all five CSVs byte
for byte.

Each pass splits the input list across two independent temporary directories
containing only verified sources, validation inputs and the replay harness.
The worker uses `-I -B -S`. Every policy gets a fresh copy of the same input.
The harness computes the producer's score before a separate reader checks
the JSON. Each pass retains input JSON and a per-policy JSON containing
events, final jobs, original metrics, producer score, prefix and perturbed
run hashes, and new-engine slices when applicable. Compare retained `a/`
and `b/` logs against [hashes.csv](../../results/phase2/validation/hashes.csv).

The perturbation adds 1,507 credits to every job released from 541 ms and
scales supply from that epoch by 9/10, rounding down. All 97,380 earlier
epoch rows and 259,680 new-engine slices per pass stayed identical. This
tests the specified prefixes only.

## Audit definitions and limits

* The [reader](audit.py) checks the two logs for byte equality before
  independently recomputing on one copy. It imports no production
  simulation or metric functions. It reconciles arrivals and subslot
  allocations with remaining work, grants, EDF ordering for foreground,
  ready queues, the rail ledger, completion timestamps and reported scores.
  It treats leakage, auxiliary power and policy requests as observed model
  fields. It does not independently calibrate those inputs or reimplement
  the candidate's admission policy.
* Legacy exposes aggregate epochs and completion timestamps. The reader
  infers service in thirds from available capacity, logged grants, shortfall
  priority, EDF and FIFO, then checks every epoch and completion. Its inferred
  waits describe an offline reconstruction. The original controller reports
  only queue stalls. For new policies, allocation lists give actual dispatch
  histories, including multiple entries for one ID in the same slice.
* The reader differences progress timestamps and cumulative credit prefixes
  to check both types of alarms and every eligible rolling interval. Alert
  counts include drain. `first3` and `done3` are absolute end times.
  `ai_max_first3` is maximum elapsed time to the end of first service. Blank
  minima indicate no complete 100 ms interval ending with that job pending.
* Group foreground work by absolute deadline. The staged workload's two
  releases form one frame. Apply the one-based nearest rank to completed
  frame latency. At 30 or 60 frames p99 equals the maximum. All eligibility
  and gate decisions use exact integers or fractions before CSV display.
* In [pairs.csv](../../results/phase2/validation/pairs.csv), `four_pass`
  against `fixed` uses the relaxed fixed-share criteria in the [plan](../PLAN.md).
  Against `legacy` it uses strict non-regression. Other rows use the same
  strict test for descriptive comparisons. `base_no_worse` is the reverse
  weak inequality on all four outcomes, ties included. Consider progress
  and cap flags separately. Five traces per scenario do not establish a
  population-level improvement.

## Separate rolling allocator audit

After the main decision, Validation reserved [12 disjoint inputs](../extension/inputs.json).
The [follow-up protocol](../extension/PLAN.md) tests the revised allocator
first on the fresh inputs and then on the original 20 as regression cases.
These outcomes leave the original failures intact.

I ran `python -B -m phase2.extension.audit` from the repository root. The
[independent checker](../extension/audit.py) regenerated all 32 pairs and
matched every field in [64 study rows](../../results/phase2/rolling.csv),
including the ordered allocation hashes. It checks per-slice conservation
and eligibility, derives priority from full credit histories, searches
credit timestamps to count rolling windows and differences service times
to check alarms. The dispatch stream comes from the frozen D15-02 engine.

| Set | Deficient windows with original allocation | Deficient with rolling allocation | AI jobs complete by 1 s under either policy |
|---|---:|---:|---:|
| Fresh | 542 / 68,528 | 0 / 68,461 | 184 |
| Regression | 37 / 125,250 | 0 / 125,067 | 307 |

Eligible interval counts vary with job completion time. The worst completion
latency per trace never increased. Worst time to first service increased by
7 ms on fresh seed 2182373 and by one third of a millisecond on regression
seed 1054129. No assurance follows for untested lockout durations, and
the extra allocator's own power costs remain unmodeled.
