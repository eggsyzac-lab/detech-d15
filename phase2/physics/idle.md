# Would auxiliary shutoff change the energy ranking?

**Yes, under the chosen idle assumptions.** At 5.5 W idle D15-02 used slightly more energy than D15-01 across all 15 archived pairs over three seconds. Giving both policies a hypothetical 4 W idle state reversed all 15 rankings. The median advantage with shutoff was only 14.861 mJ, about 0.07% of a 21 J run. This post hoc accounting experiment leaves the [primary evaluation](../PLAN.md) unchanged.

## Matched comparison

The [input table](../../results/phase2/regression.csv) contains paired runs of the same 15 archived D15-01 workloads. All 30 runs completed with both queues empty. The [script](idle.py) reads just that file, checks its digest, verifies each original constant-idle energy and rejects incomplete runs. It uses the existing dispatch histories through their reported completion times. No new holdout cases or engine changes enter this analysis.

The modeled end-of-work signal arrives at 1,000 ms. A timer starts when this signal has arrived **and** both queues have drained. The first ten consecutive idle milliseconds draw 5.5 W. From the next millisecond the auxiliary load shuts off, reducing draw by an assumed 1.5 W. No future demand is inspected. The timer would reset on new work. Here no further jobs are released. At each shutoff the ledger charges 500 µJ to enter and prepays 500 µJ for eventual exit. This covers one full transition cycle even if the device remains idle at 3,000 ms. Transition duration, wake latency and temperature feedback are outside this arithmetic model.

Let L = 3,000 − finish_ms and G = max(0, L − 10). Energies are in µJ. For each policy the ungated total equals work energy + 5,500L. The gated total equals the ungated total − 1,500G + 1,000 if G is positive. The script also accumulates these costs one millisecond at a time and checks both answers.

## Results

Savings equal D15-01 energy minus D15-02 energy at 3,000 ms. Positive values favor D15-02. Each cell shows median with the observed minimum and maximum. The [paired CSV](../../results/phase2/physics/idle.csv) gives both work energies, both finish times, sleep durations, common-time energies and the crossover per input.

| Archived inputs | Finish lead, ms | Savings at 5.5 W, µJ | Savings with shutoff, µJ |
|---|---:|---:|---:|
| Mixed, 5 | 7 [1, 15] | −104 [−322, −56] | 10,407 [1,444, 22,178] |
| Render, 5 | 10 [8, 12] | −181 [−235, −103] | 14,765 [11,848, 17,812] |
| Noisy, 5 | 20 [16, 26] | −663 [−865, −323] | 29,303 [23,677, 38,135] |
| All 15 | 10 [1, 26] | −188 [−865, −56] | 14,861 [1,444, 38,135] |

Both policies gated once on every pair. Equal waits and transition charges therefore cancel in each paired difference. The crossover idle power in watts equals work-energy savings in µJ divided by 1,000 times the finish lead in ms. It ranges from 5.444000 to 5.487125 W, with median 5.4798125 W. Below each pair's crossover, finishing earlier saves energy. For mixed seed 93323, a 1 ms lead and 5,444 µJ work saving yield a 56 µJ loss at 5.5 W but a 1,444 µJ saving at 4 W.

The ranking depends on resolving small differences. A change in leakage, asymmetric wake costs or another job arriving during the wait can invalidate the calculation. Even when useful for one policy, gating might help both equally. To test the hypothesis on hardware, first establish which auxiliary loads may sleep without interrupting required services, then measure transition energy, idle duration, leakage and next-job wake latency over repeated arrivals.

## Reproduction

I ran both commands from the repository root. The first writes the table. The second compares a fresh calculation against it.

```text
python -B phase2/physics/idle.py --write
python -B phase2/physics/idle.py
```
