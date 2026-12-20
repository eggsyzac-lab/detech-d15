# Independent reproduction of D15-01

**20 December 2026 · Synthetic simulation.** All ten primary traces met the
four numerical gates against fixed 25% service. The simpler floor policy
matched all four D15 outcomes on every mixed trace. The evidence for a
benefit from the deadline term is limited to particular cases. The model
also exceeded the nominal rail cap in 145 primary D15 epochs. **The
candidate failed the separate job-level starvation reporting requirement.**

## What reproduced

| Claim | Observation | Verdict and evidence |
|---|---|---|
| Same exogenous data and initial conditions | 15 precommitted hashes verified before simulation, freshly decoded for each policy | Supported · [trace manifest](../validation/traces.json) |
| Clean reproduction | 75/75 pairs of raw logs byte-identical across two isolated runs, 95,425 epochs per pass | Supported · [SHA-256 ledger](../results/validation/hashes.csv) |
| Accounting | Independent queue reconstruction matched every completion, remaining credit, summary field and aggregate queue alert. All 75 runs finished their assigned jobs | Supported · [run ledger](../results/validation/runs.csv) |
| Reporting every individual AI job denied service for 100 ms | A retrospective check found 777 job-level streaks and zero aggregate alerts in the 60 active runs | Contradicted · [independent job audit](JOB-TEST.md) |
| No observed dependence on changed future data | 75/75 prefix tests passed, 36,825 unchanged event rows per pass. Current-tick decisions also survived a supply-only change at the boundary | Supported for tested prefixes · [replay harness](../validation/replay.py) |
| Four numerical gates against fixed | Mixed 5/5, render 5/5, noisy sensitivity 4/5 | Supported on the primary set · [paired results](../results/validation/pairs.csv) |
| Protection against every realized energy excursion | Primary D15 peak 15,835 µJ in one ms, fixed peak 13,284 µJ | Contradicted in simulation · [run ledger](../results/validation/runs.csv) |
| A general advantage over the floor policy | D15 performs similarly on AI service. It prevents several render misses | Inconclusive · [paired results](../results/validation/pairs.csv) |

The [plan](PLAN.md) requires separate safety evidence. The `four_pass`
column only covers the four numerical gates. See [testing](TESTS.md) and
the [lead decision](FINAL.md) for the full assessment.

## How large were the differences?

Each row summarizes five independent seed pairs. Values are medians with
min–max ranges, rounded here. Differences use D15 minus fixed. The energy
column includes the drain, and the service gain uses the first 1,000 ms only.

| Scenario | AI gain (%) | p99 ratio | Miss difference (percentage points) | Energy difference (J) |
|---|---:|---:|---:|---:|
| Mixed | 108.36 [106.28, 113.21] | 1.000 [1, 1.0435] | 0 [0, 0] | −4.234 [−4.392, −4.141] |
| Render | 89.77 [85.14, 95.86] | 1.000 [0.9901, 1] | −3.33 [−6.67, 0] | −4.673 [−4.761, −4.202] |
| Noisy | 197.64 [180.46, 212.39] | 1.000 [1, 1] | 0 [−1.67, 1.67] | −5.644 [−5.743, −5.365] |

[Unrounded ranges](../results/validation/ranges.csv) describe this small
sample only. With 30 or 60 jobs, the nearest-rank p99 is the maximum.
An extra miss moves the fraction by 3.33 or 1.67 percentage points,
already greater than the allowed 0.5 points. On noisy seed 279523,
job `f00023` reached its deadline of 1,200 thirds exactly under fixed
and finished one third of a millisecond late under D15. This explains
the only change in miss classification on that trace, from 27 to 28
misses out of 60. Even the foreground-only control missed 112 of 300
noisy deadlines across seeds. No policy makes these noisy traces reliable.

### What the energy difference means

All active policies finish the same requests. Across five mixed windows,
D15 used 63.998 J versus 54.556 J for fixed. Including 89 versus 3,973 ms
of summed drain changes the totals to 65.299 versus 86.598 J. A fixed cap
on AI transfers during idle foreground prolongs the modeled base load.
Changing idle power, the drain policy or the foreground workload can
change the energy result. Foreground-only excludes optional work.

During the 10,000 primary window epochs D15 exceeded 15,000 µJ on 93
mixed and 48 render epochs. Four more occurred during render drain.
Total positive excess was 69,380 µJ. Fixed had zero excursions. The
noisy D15 sensitivity added seven. In `mixed-39079-d15.json`, event 116,
the forecast of 5,500 + 1,187 × 8 = 14,996 µJ permitted the grant. A
fractional foreground arrival used another 141 × 5 = 705 µJ, giving
15,701 µJ. Forecast protection holds even though actual modeled use
exceeds the target. No real rail was measured.

### What the original stall check missed

The frozen simulation and my original audit counted consecutive epochs
with a nonempty AI queue and **zero service to the entire queue**. Across
all held-out runs the longest such streak was 81 ms. The `max_denied` and
`stalls` fields in the run ledger measure only that condition. Service to
one FIFO job clears the queue counter while other jobs can keep waiting.

The [retrospective monitor](../results/monitor/heldout/summary.csv) and
[independent job audit](JOB-TEST.md) found that 78 of 100 D15 render jobs
waited at least 100 consecutive full milliseconds without service. The
longest gap was 414 ms. In the noisy stress cases 90 of 100 D15 jobs met
the threshold, with gaps up to 565 ms. None of the 100 mixed D15 jobs
crossed it. Eventual completion preserves the equal-work calculations.
Offline detection cannot establish timely supervisor alerts in the
frozen candidate. The four numerical gates alone cannot qualify a win.

### Which logic matters?

Mixed job histories match floor-only for every seed. Internal service
can differ. At 829 ms on seed 93323 D15 granted 275 credits and floor
granted 316. On render, D15 AI service differs from floor by −0.479%
to +0.975%, while total misses fell from eight to two over 150 jobs.
On seed 267257, jobs `f00002` and `f00017` finished exactly on their
deadlines with D15 and one third late with floor. The same resolution
limits both these apparent wins and the noisy failure. Test finer service
intervals and a work-conserving baseline before attributing the fixed-share
gain to deadline arithmetic.

## Reproduce from the repository root

Tested on Windows 11 10.0.22631 SP0, CPython 3.14.6 AMD64, standard library.
No Linux, other Python build or hardware measurement was exercised by this
reviewer. The [frozen candidate](candidate.sha256) manifest SHA-256 is
`18df58741b0839bad7a328f633fee329dd840e23c586f1f60620046ccd33f9b9`.

```text
python -B validation/freeze.py
python -B validation/replay.py --keep ../validation-raw
```

Use a new local directory for `--keep`, outside the repository if preparing
a release. Omitting it uses temporary storage. The two clean copies under
`a/` and `b/` each contain 15 trace JSON files and 75 per-policy JSON logs.
Each log has `events`, `jobs`, producer `metrics` and prefix and changed-suffix
hashes. The optional companion archive contains one copy. Verify logs against
[hashes.csv](../results/validation/hashes.csv) and inputs against
[traces.json](../validation/traces.json). Names follow
`scenario-seed[-policy].json`. The first two runs used the split calls below
from the validation directory so the raw events could be generated while the
audit code was being completed.

```text
python -B -c "from replay import *; reproduce(Path('../../../work/vraw'))"
python -B -c "from audit import *; audit(Path('../../../work/vraw'),ROOT/'results/validation')"
```

The pre-run seed and trace freeze used `python -B validation/freeze.py --freeze`
once from the root. The existing manifest cannot be overwritten by this command.
The integrated check uses `python -B validation/replay.py --out ../../work/vcheck`.
This additional pair of clean runs reproduced all four CSV files byte for byte.
The temporary directories start with only checked sources, configurations,
validation inputs and the replay harness. The producer runs with isolated
Python, no site packages, no bytecode cache and no prior results.

The [independent audit](../validation/audit.py) reads JSON without importing
the simulation package. It reconstructs subslot capacity from quotient and
remainder, serves eligible jobs in priority order using logged grants,
recomputes completion time, misses and exact integer balances, and rebuilds
energy from service and logged leakage and auxiliary terms. It checks all
producer summary fields exactly on one copy after proving byte equality.
This checks accounting and service conditional on grants. It does not
independently calibrate leakage, verify the circuit on hardware or establish
the physical model. Ratios and gates use exact fractions before CSV display.

The suffix experiment doubles job sizes for releases at or after 491 ms and
halves actual usable supply from 491 ms onward. It compares every field of
events 0–490 plus decision and forecast fields at 491, a time without any
new integer-boundary release in these scenarios. A finite prefix test cannot
exclude every possible future dependency. No held-out outcome changed a policy.
