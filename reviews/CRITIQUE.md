# D15-01 adversarial review

## Before comparisons

These challenges were specified from the packet before viewing results. They are hypotheses and derived checks. The first example is a circuit-level stress input with an imposed forecast. It is separate from the frozen workload generator.

### C1 · High · A demand overestimate can make the deadline term costly

Use [the two-epoch fixture](challenges/overprediction.csv) after reset and eight valid cool ticks with zero backlog, D=0 and N=1. Each row supplies one full millisecond. Q in the drain row is an upper limit, so present only the remaining AI queue. The foreground job is due at the end of epoch 0. The second window has no foreground work. Rails draw a stipulated constant base of 1,000 µJ per active epoch plus 8 µJ per AI credit actually served. Stop after the measurement window if complete.

**Derived prediction.** S=4 is the smallest capacity with a positive fixed share. D=4 exactly fits one epoch, while F=3 is ready and no further work arrives. Fixed share and floor-only may issue one AI credit. D15 reserves four and issues zero, wasting one service slot. Both policies can finish all three foreground credits on time. D15 must drain the AI job. The accounting predicts 2,008 versus 1,008 µJ from window start, excluding the identical preamble. This exposes a possible denial from forecast error. It says nothing about the prevalence of that error.

**Resolution.** Replay the fixture against production logic, then repeat with D=3 and with F=4. In the latter case a fixed grant could cost a deadline. For the campaign, compare D15 with floor-only and fixed at the same caps and ask whether the additional reserve ever prevents a miss.

### C2 · Critical · Postponement and unequal work can look efficient

Count AI credits served inside the measured window separately from issued grants. Reconstruct each queue from arrivals minus actual service and check every deadline once. Charge idle-inclusive combined logic and DRAM energy through the last completion, including drain. Zero baseline service or incomplete work bars a win. Comparing truncated totals can reward deferral. Comparing with foreground-only can change the work itself.

**Resolution.** Require per-trace reconciliation of submitted and completed jobs, identical arrivals and initial conditions, idle energy and cutoff. Keep credits separate from task completions. Report a sensitivity to an additional constant platform load using ΔE = ΔE_rails + P_extra × Δt with seconds and joules, clearly outside the primary rail criterion.

### C3 · High · Warm-start lockout can hide behind a short cold trace

Under constant 15 W, 35 °C intake and 3 K/W, equilibrium is 80 °C. From 81 °C the ideal single node never reaches 75 °C at this power. A held controller therefore cannot recover. If denying AI lowers power, the recovery depends on that residual load. At 3 K/W even 13.5 W equilibrates above release at 75.5 °C.

**Resolution.** Check actual temperature, quantization, denial streaks and reported stalls with continuous AI demand, including drain. Require a separate recovery case in which base power actually permits cooling and eight valid cool ticks. Do not generalize a short trace to steady operation or acoustic performance.

### C4 · High · A predictor can leak future demand or understate capacity risk

Changing only a future burst must leave every earlier input to the decision and each grant unchanged. Prioritize ready foreground on an unexpected shortfall even if the earlier grant is large. Never treat a grant as delivered data. A causal predictor can still systematically overreserve on alternating workloads or fail on late arrivals.

**Resolution.** Apply the suffix test to both demand and supply. Check prediction errors of both signs, late bursts and blocked service. Retain failures by seed, including protected states and incomplete cases. Require latency and miss-fraction gates jointly, since completed-only percentiles may omit the worst jobs.

### C5 · Medium · A shared guard may explain the apparent benefit

All active baselines already deny infeasible, over-budget, hot and invalid cases. Any advantage over fixed could come from using the idle foreground share. The hardware cost of the extra deadline comparison needs its own justification.

**Resolution.** Count divergences from floor-only, compare deadline and AI outcomes, and inspect simple-policy counterexamples. A synthesis count for a single design cannot establish incremental area or energy. Request matched logic comparisons and measured costs before adopting the extra term.

## Development findings

The original section above ends just before this heading. Its SHA-256 including the final LF is `6d8f966b13a9763ca2ef27ed90592813d0db2b45f608af37332e991924941d48`. The [plan digest](plan.sha256) also binds the input fixture. These checks use the [candidate](candidate.sha256) and seed 42 for development. Reproduce from the project root with `python -B -m reviews.challenges.replay`. The [runner](challenges/replay.py) rewrites four CSVs under this review only.

### C1 · Supported · Circuit replay and derived accounting

The [fixture results](challenges/fixture_results.csv) confirm the 1,008 versus 2,008 µJ result using production admission and independent service arithmetic. For D=3, F=3, all three policies finish together. For D=4, F=4, fixed and floor-only miss the deadline while D15 protects it. The same forecast gives different rankings depending on actual ready work. Energy uses the fixture's stipulated base, separate from the full simulator's power model.

The independent [development cases](../results/dev/metrics.csv) include a related failure using the production predictor. In the 8 ms cold-prior case, fixed serves all 322 AI credits, D15 serves 110 before drain, and both finish foreground in two-thirds of a millisecond. D15 looks cheaper at cutoff (49,130 versus 50,826 µJ), then costs 56,326 µJ after the extra millisecond. This is an adverse short case, with seven startup epochs.

### C2 · Critical · Savings depend on what happens after completion

**Supported for the frozen task boundary, inconclusive for sustained use.** In mixed replay, fixed drains 772 ms and uses 16.948096 J. D15 finishes by 1,000 ms at 12.714912 J. Both serve 689,789 foreground and 470,458 AI credits, so the assumed 5 and 8 µJ per credit contribute exactly the same 7.212609 J. The remaining difference comes from background activity, elapsed time and leakage. No inference about cheaper transfers follows.

* Keeping the original stop rule and adding an illustrative 1 W system load for each active second makes D15's 4.233184 J advantage grow to 5.005184 J. This sensitivity omits conversion losses.
* **Exploratory common horizon.** If the machine stays powered, D15 breaks even at an average post-completion draw of 4.233184 J / 0.772 s = 5.483399 W. The [sensitivity replay](challenges/sensitivity.csv) extends D15 through fixed's end with no new jobs, the same supply and the model's existing idle behavior. It verifies the original energy prefix. D15 consumes 16.953624 J, **5,528 µJ more** than fixed. This tiny reversal demonstrates boundary dependence. It cannot establish a physical loss. Blank entries omit incomplete pairs or D15 finishing later.

Measure real idle transitions, retention, wake-up and background loads. Repeat at fixed wall time as well as fixed completed work. Keep the frozen decision intact.

### C3 · Supported · Lockout through cutoff

In [development replay](challenges/development.csv), hot and lockout remain held for all 3,000 epochs, flag the first stall at zero-based millisecond 99, and leave 460,000 AI credits. End junction estimates are 76.95 and 85.13 °C. Recovery starts with a cooler spreader, raises the same stall and first enters RUN at millisecond 223. This comparison changes both starting nodes. Permanent lockout remains **inconclusive**. The [independent thermal bounds](PHYSICS.md) explain why the residual load, heat path and intake matter beyond this horizon.

### C4 · Critical · A forecast bound does not enforce a physical rail limit

**Contradicted · simulation.** Fixed has zero modeled overruns on mixed. D15, floor-only and the exploratory reclaim policy each have 24. Of D15's [24 event rows](challenges/mixed_overruns.csv), 23 start with zero predicted demand and then serve newly arrived foreground within the epoch. The other row, millisecond 848, underestimates leakage by 1 µJ. At millisecond 433, the peak, 5,502 + 8 × 1,187 = 14,998 µJ fits the 15,000 µJ forecast limit. The additional 167 foreground credits cost 835 µJ, bringing use to **15,833 µJ**. The digital checks in [Testing](TESTS.md) and these overshoots can both be correct.

The [forecast sweep](../results/sweep/metrics.csv) also cuts both ways. At −10% supply estimate, D15 prevents both of floor-only's two misses. At −25% D15 serves 2,400 fewer AI credits than floor-only with zero misses and the same tail. Even the 8 W case with 568 D15 overruns cannot be rescued by demonstrating forecast arithmetic alone.

**Review of the proposed exploratory guard.** For non-traffic energy U, maximum usable service M, AI grant g and cost c, actual energy is bounded by U + 5M + max(0, c−5) × min(g,M) when total service cannot exceed M. An assumed M must be enforced or bounded independently of observed trace maxima, including drain. U must include auxiliary activity and an upper bound on delayed leakage. Characterize the proposed 10 µJ margin across temperature, delay and process corners. If U + 5M exceeds the cap, denying AI cannot guarantee compliance. Require a separate base-power response and count the cost of conservatism in starvation and completed work. Do not promote guard experiments on development cases to confirmation.

### C5 · Inconclusive · Incremental hardware value

The [grant comparison](challenges/sensitivity.csv) finds D15 and floor-only differ in just five of 1,000 measured mixed epochs. At least one difference can propagate through later state. The count measures divergence, not independent improvements. Both deliver 470,458 AI credits, zero misses and 16⅓ ms p99. The extra deadline term can still help. In pressure, D15 avoids all 20 floor-only misses at a cost of 142 window credits and one extra drain epoch. Alternating demand improves from ten misses to zero.

**Exploratory simpler policy.** In the challenge runner only, use greedy if D=0 and fixed otherwise, keeping all guards. This checks idle reclaim, a concern raised by the [evidence audit](EVIDENCE.md). It matches D15's mixed service, misses, p99 and overrun count. In render it delivers 528 more window credits but incurs one miss against D15's zero. The shared infeasibility guard still needs window capacity. No hardware savings have been measured. Require fresh paired traces with bounded in-flight traffic, matched power enforcement, and a separate implementation cost comparison.

## Review after independent validation

**Subsequent reporting correction.** Stall counts in this review describe aggregate queue activity. The [independent per-job audit](JOB-TEST.md) later found missed job alerts, including 78 in D15 render. This blocks an overall pass even where all four numerical gates passed.

**Decision.** Retain the admission block for further research. Withhold both a general efficiency claim and a recommendation to implement the deadline term in a product. The most defensible positive result is fewer late render jobs under synthetic contention. The strongest objection is that simpler idle reclaim explains the mixed throughput result, while every primary D15 run exceeds the nominal rail target during some epochs.

I reviewed [validation runs](../results/validation/runs.csv), [paired comparisons](../results/validation/pairs.csv), [hashes](../results/validation/hashes.csv) and the [suffix test](../validation/replay.py). The [review checker](challenges/check_pairs.py) re-evaluates the gates from Validation's summary rows and checks both clean-run digests for all 75 logs. Run `python -B -m reviews.challenges.check_pairs`. Only Validation ran the held-out policy comparisons.

| Affected claim | Verdict and evidence | Remaining objection |
|---|---|---|
| More AI service than fixed under the frozen gates | **Supported · simulation.** Five mixed and five render pairs pass all four metrics. All work finished. Queue alerts were zero, but the [job audit](JOB-TEST.md) found 78 missed D15 alerts in render. | A rigid 25% share cannot recover idle bandwidth even in drain. The 30- or 60-job p99 is the maximum. One more miss alone exceeds 0.5 percentage points. Five traces per class cannot establish robustness. |
| The deadline term explains the gain | **Contradicted for mixed · simulation.** All five floor-only runs exactly match D15 on all four primary measures. **Supported for some render deadlines.** Summing the five render logs gives eight missed jobs under fixed and floor-only, two under D15 and zero with foreground alone. | Floor-only gives 1,522 more credits and the same zero misses on render 40193, using 10,936 µJ less. D15's best render gain over floor-only is below 1%. The counts describe these traces only. |
| No degradation from admitting AI | **Contradicted · simulation.** On mixed seed 93323 the p99 moves from 46 to 48 thirds of a millisecond versus fixed, within the accepted 5%. Foreground-only takes 42 thirds. Noisy 279523 fails the miss gate with 28/60 versus 27/60 despite an equal 25 ms tail. | The relative gate tolerates some slowing. Only four of five noisy pairs pass. Check absolute deadlines, producer stalls and foreground-only latency alongside fixed. |
| Power compliance | **Contradicted · simulation.** D15 exceeds the target in 141 of 10,000 primary measured epochs and another four in drain. Fixed has zero. D15 peaks at 15,835 µJ in 1 ms. | The [exploratory guard](../results/checks/headroom.csv) clears the 24 mixed development overruns but reduces window AI by 47,035 credits, adds 52 ms drain and still leaves hot-start backlog. Require new inputs before confirmation. |
| Energy reduction transfers to a continuously powered laptop | **Inconclusive · derived sensitivity.** Dividing each primary energy saving by the earlier finish gives a post-completion break-even of 5.4832–5.4855 W. | This narrow band tracks the assumed idle cost. No measured power states or synchronized whole-system data exist. |
| Future-data dependence | **No leakage detected · tested paths supported.** Validation changed future work and supply after 491 full epochs and checked earlier events, including the next grant before revelation of its supply. | This one cut cannot prove nonanticipation for every arrival and thermal history. Randomize cut positions and separate demand from supply changes in the next campaign. |

The next discriminating comparison should give every policy the same calibrated power bound, retain floor-only, add idle reclaim, and price the time spent after early completion. Include late fractional arrivals, long hot starts and a fresh validation set. Application quality, enclosure acoustics and physical efficiency remain **not run**.
