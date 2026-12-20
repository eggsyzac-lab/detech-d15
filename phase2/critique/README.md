# D15-02 adversarial review

**Subsequent test.** This record preserves the critique before the additional experiment. The [separate rolling allocator](../extension/ROLLING.md) now covers the 128-credit split below. See the [independent follow-up audit](../validation/VALIDATION.md) for residual latency costs.

**Keep the dispatch ledger and job diagnostics. Retain foreground priority as the simpler reference.** The reservation trades foreground delay for AI latency. It loses some comparisons and can cause an avoidable miss. The service thresholds detect important failures but cannot guarantee timely completion.

## Evidence and method

After the [preregistration](PREREG.md) and candidate freeze, I ran two commands at the repository root.

```text
python -B -m phase2.critique.probe
python -B -m phase2.critique.compare
```

[Probe](probe.py) executed 45 constructed runs and 63 development runs with seed 42, each paired with a replay through its full horizon. The short witnesses have no drain. [Compare](compare.py) reads the independent [180 validation rows](../../results/phase2/validation/runs.csv) without running those workloads. All results below are simulations or arithmetic on their outputs. No hardware or application was measured.

## Which policy wins?

The [paired differences](../../results/phase2/critique/comparisons.csv) subtract comparator from candidate. The four-measure dominance flag requires no worse foreground misses, foreground p99, AI window credits and work energy, with at least one strict improvement. The ten-measure flag adds AI window completions, AI p99, job and weak alerts, deficient intervals and aligned budget violations. These are descriptive checks in addition to the [frozen gates](../PLAN.md).

* **High · Unique scheduler advantage contradicted.** Matched foreground priority has lower foreground p99 on all ten primary traces by 1–1⅔ ms. Both have zero misses, identical numbers of completed AI jobs in the first second, and no primary service-threshold failures. Priority dominates on the four measures in four mixed cases. D15-02 has lower AI p99 in all ten and serves 2,310–3,485 more credits on each render trace. Neither dominates across all ten measures throughout. On staged stress seed 578309 priority serves 2,061 more credits, reduces foreground and AI p99 by 2 and 26 thirds, and saves 10,982 µJ through finish.
* **High · Render benefit over fixed with reclaim supported.** Reclaim misses seven render deadlines across five traces against zero for D15-02, though it delivers 638 more credits on 1091471. The FIFO ablation matches D15-02 on all four task measures and AI window completions on every primary trace, but accumulates 72 render job alarms. Rescue trades up to 44 thirds longer AI p99 for relief of long waits. Credit counts alone conceal this.
* **High · Strict upgrade over legacy contradicted.** D15-02 costs 25 and 43 µJ more through finish on mixed 725243 and 902479. These small differences fail the exact test and have no established physical significance. Common-time energy with the prescribed idle assumption increases on every primary trace against legacy, priority and fixed. The old [regression](../../results/phase2/regression.csv) also shows noisy 51817 increasing from 21 to 22 misses versus legacy.

## What can still fail?

**Critical · Allocation can fail with enough supply.** The [job records](../../results/phase2/critique/jobs.csv) show one 20,000-credit job receiving one credit every 99 ms. It avoids the zero-service alarm but triggers one weak alarm and 2,701 deficient rolling intervals. Raising each opening to 64 credits clears all three diagnostics while delivering just 640 credits, or 3.2%, in one second. No job completes. Overlapping windows are dependent.

In `pulse128`, simultaneous jobs need 20,000 and 64 credits. Each 99 ms opening supplies 42, 43 and 43 credits in succession. FIFO tie-breaking lets the first job take 85 before the second gets 43. The small job finishes at 197⅓ ms with a weak alarm and 292 deficient windows. **Derived alternative.** Allocate (42, 22, 0) to the head and (0, 21, 43) to the follower. Both receive 64 at identical aggregate cost. The follower would finish at 99 ms. Test limiting rescue to the remainder of the current tranche before serving surplus. This is an untested redesign.

**High · Reserve and surprise releases.** In [the slice records](../../results/phase2/critique/slices.csv), `reserveThenOutage` offers 1,290 foreground credits due in 10 ms. A nine-ms supply outage begins after the first ms. D15-02 diverts 159 credits to AI and misses by one third of a millisecond. Priority finishes foreground immediately. Both finish 1,200 AI credits at 153,536 µJ. In `unknown12W`, both policies spend 11,996 µJ before 430 foreground credits arrive in the last third. Four µJ cannot fund even one. Foreground alone meets the deadline. Removing the future arrival preserved the earlier 23 slices. Causality does not guarantee protection.

**Critical · Budget scope.** [Aligned checks](../../results/phase2/critique/witnesses.csv) retain all ten excesses when base demand alone exceeds a 3 W cap. The 99, 100 and 101 ms outages produce 0, 1 and 1 job alerts. Hot restart leaves 460,000 AI credits and 20 job alerts. Recovery and blocked supply also trigger alerts. A blocked client must keep reporting waits.

**Derived moving-window sensitivity.** Spread each ms of modeled background energy evenly over its three slices. On mixed seed 42, three consecutive slices beginning at third 2,531 consume 48,602/3 ≈ 16,200.67 µJ despite compliant aligned milliseconds. The ledger enforces aligned energy. A sliding limit, outstanding traffic and uncertain credit costs need different checks.

**High · Energy ranking depends on horizon.** [Extended thermal replay](../../results/phase2/critique/horizons.csv) preserves every original event except the window marker, then continues idle heat and leakage dynamics through 3 s. On render 42, D15-02 saves 38,358 µJ over legacy through finish, costs 142 µJ more with constant idle padding, and costs 48 µJ more with dynamic idle (24.412516 versus 24.412468 J). Against priority its dynamic total is 13 µJ lower. These margins do not establish a battery advantage. Compare fresh inputs under a measured idle law and bounded actuation delay.
