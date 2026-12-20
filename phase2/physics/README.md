# D15-02 energy and thermal sensitivity

**Development simulation only.** The scheduler can spend exactly the remaining energy in its model because it knows the current leakage term and each transfer cost before service. An actual power controller would have to estimate both quantities, account for work already in flight and reserve enough budget to cover the error.

## Results on seed 42

**The energy ranking depends on the idle assumption.** All 112 runs completed. D15-02 used less energy through its own finish than matched fixed share in all 16 combinations of scenario, cap and reserve. It consumed slightly more in all 16 at the common 3 s horizon under either idle model. Differences in temperature-dependent leakage and auxiliary draw are small enough that calibration could reverse that ordering.

For 15 W mixed without reserve, D15-02 finished at 1.000 s versus 1.788 s for fixed. Equal work cost 12.714987 versus 17.035762 J to finish. The 4.320775 J advantage breaks even at 4.320775/0.788 = 5.4832 W idle. At a common 3 s it instead costs an extra 13.225 mJ with flat idle or 2.483 mJ with evolving temperature. The latter difference comes entirely from leakage. Both paid 7.212609 J for service, 10.5 J fixed and 4.5 J auxiliary. The paired savings claim therefore needs a measured tail power state, wake-up cost and dwell time.

| D15-02 case | Reserve µJ/ms | AI credits in 1 s | AI jobs done in 1 s | FG misses | FG p99 ms | Energy to finish J |
|---|---:|---:|---:|---:|---:|---:|
| 15 W mixed | 0 | 470,458 | 20 | 0/60 | 14.67 | 12.715 |
| 15 W mixed | 1,200 | 461,874 | 19 | 0/60 | 14.67 | 12.764 |
| 15 W render | 0 | 389,250 | 16 | 0/30 | 32.33 | 13.821 |
| 15 W render | 1,200 | 352,941 | 15 | 0/30 | 32.33 | 14.068 |
| 12 W mixed | 0 | 364,543 | 15 | 0/60 | 15.00 | 13.407 |
| 12 W mixed | 1,200 | 231,937 | 9 | 0/60 | 16.67 | 14.659 |
| 12 W render | 0 | 268,146 | 11 | 0/30 | 32.33 | 14.778 |
| 12 W render | 1,200 | 138,412 | 5 | 5/30 | 36.33 | 16.156 |

At 12 W render the reserve increases foreground misses to five versus four for equally guarded fixed share. In noisy demand it increases D15-02 misses from 18 to 25 of 60. A static reserve has a real opportunity cost inside this model.

For D15-02 across the four traces at each cap, these are counts of over-budget milliseconds out of 12,000 including idle. The columns are separate perturbations of the same schedules. They do not estimate independent failure probabilities.

| Cap | Reserve µJ/ms | Nominal | +1% service | +5% service | +10% service | +2 K | Combined | Combined peak µJ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 15 W | 0 | 0 | 974 | 1,208 | 1,271 | 968 | 1,216 | 15,618.8 |
| 15 W | 1,200 | 0 | 0 | 0 | 0 | 0 | 0 | 14,358.8 |
| 12 W | 0 | 0 | 3,206 | 3,458 | 3,853 | 3,135 | 3,649 | 12,478.5 |
| 12 W | 1,200 | 0 | 0 | 0 | 0 | 0 | 0 | 11,216.5 |

Even with the reserve, 12 W mixed produced an estimated peak third-millisecond average of 16.324 W. This is consistent with limiting the integral over the whole millisecond. The longer thermal question remains open. These short runs all start at 60 °C with a 55 °C spreader and 35 °C intake. The assumed 3 K/W path with 1 W entering the spreader gives steady Tj = 35 + 3P − 0.45 °C under constant load, or 79.55 °C at 15 W and 70.55 °C at 12 W. At 40 °C even 12 W reaches 75.55 °C. A workload that cools briefly can still leave insufficient recovery margin under sustained load.

**Recommendation.** Measure client-specific incremental rail energy, thermal gradients and power-state transition costs first. Replace the fixed reserve with bounded estimates per operating state, explicitly charging pending traffic. Test independent interval limits for short transients and sustained heat rejection. Repeat at matched noise and warm intake with service, foreground deadlines and idle energy all included.

## Method

From the repository root, run `python -B phase2/physics/check.py` to regenerate and compare the two CSVs in memory. I used `python -B phase2/physics/check.py --write` to create them. The [script](check.py) uses the stable engine with SHA-256 `dd84259f39e84ad2c95ca378163566484faaf6b0fe4c7b9469d66fdc607cc232`. It leaves the engine files unchanged. Only the seed 42 development cases mixed, render, noisy and staged are used.

The [time table](../../results/phase2/physics/time.csv) covers seven foreground-plus-AI policies at 15 and 12 W with zero or 1,200 µJ reserved per millisecond. Each replay runs to 3,000 ms with `horizon_ms=3000`. For each run I reconstructed the original stop from the latest job completion rounded up to milliseconds, with a 1,000 ms minimum and 3,000 ms cutoff, and checked the prefix energy against the engine's work total. I charged the remaining time twice in separate sensitivity cases, once at 5.5 W and once with the engine's evolving leakage, 3.5 W fixed load and auxiliary draw. Each paired comparison requires both queues to finish. Temperature and energy are recalculated independently from the same service schedule.

Power is measured here only as **modeled interval energy divided by time**. The illustrative third-millisecond average spreads background uniformly and places each dispatch's full cost in that third. Its sum integrates to the exact modeled energy. A 1 ms budget allows narrower intervals above that average. Waveforms, rail transients and actual issue latency were not measured.

## Uncertainty and a possible reserve

The [stress table](../../results/phase2/physics/uncertainty.csv) reprices each fixed service history while independently evolving the two thermal states. No dispatch decisions are rerun with knowledge of future errors. The nominal leakage assumption is 500 exp((Tj−60)/40) µJ per ms, rounded to the nearest µJ. Variants raise both credit prices by 1%, 5% or 10%, or add a 2 K local offset to leakage temperature. The combined case uses +5% credit prices and 600 exp((Tj+2−60)/33.105) µJ/ms. The coefficient and local offset are hypotheses. The 33.105 K scale comes from [De Vogeleer et al., 2014, Figs. 4–5 and Table II](https://arxiv.org/pdf/1404.3381#page=5), who fit CPU power on Exynos hardware. Their exponential fit improved on simpler fits over 25–85 °C. The narrower range in Table III was less decisive. This stress transfers a curve shape only. [HotLeakage, Zhang et al., 2003, §§2–3](https://www.cs.virginia.edu/~skadron/Papers/leakage_tr2003_05.pdf) separates subthreshold and gate leakage and models process variation. Neither source calibrates D15.

For the exploratory reserve I reduced spendable room at each dispatch, carrying the same unused 1,200 µJ through all three thirds. This margin is neither charged as energy nor deducted three times. It can limit foreground work too. Under the combined perturbation the following **conditional** bound applies.

1. Assume no more than 1,354 credits/ms at nominal costs 5 and 8 µJ. Service-price uncertainty at +5% is bounded by 541.6 µJ. At 12 W the 3,500 µJ fixed term alone tightens this to 425 µJ.
2. For nominal T in 35–90 °C and a perturbed node no more than 1 K hotter, a further 2 K local offset gives leakage error ≤ 600 exp((T+3−60)/33.105) − 500 exp((T−60)/40) + 1 µJ including rounding. The first exponential's derivative is already larger at 35 °C and grows faster. The maximum at 90 °C is below 569 µJ.
3. The sum is less than 1,200 µJ at either cap. A full reserve requires uncontrollable base energy ≤ cap − reserve. Nominal base in the stated temperature range is at most 3,500 + 1,500 + 1,059 µJ. Extra background uncertainty, uncharged transfers, different capacity, another temperature range or a larger coefficient can invalidate this bound. The simulation checks the temperature and service premises on its own traces only.
