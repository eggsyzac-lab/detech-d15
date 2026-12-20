# D15-01 implementation and experiments

**Scope.** D15-01/replay-1 models admission, synthetic ready queues and heat. Only [the admission block](../rtl/d15_admit.sv) is synthesizable. The predictors, power policy, memory arbitration and sensors are software assumptions. This code makes no hardware changes.

## Reproduce locally

Run from the repository root with Python 3.11 or later. The same commands work in PowerShell and a POSIX shell with Python on PATH. The model, generators, tests and plots use only the standard library. Output files in the named destination are replaced.

```text
python -m unittest discover -s tests -v
python -m d15 verify --vectors data/controller-vectors.csv
python -m d15 simulate --config configs/mixed.json --seed 42 --out results/mixed
python -m d15 dev --seed 42 --out results/dev
python -m d15 sweep --seed 42 --out results/sweep
python -m d15 export --out build/vectors.txt --seed 42 --count 10000
python rtl/check.py
```

The last command runs available optional HDL tools. It reports missing tools and fails on failed commands. Check the logs before claiming verification. Use upstream Icarus Verilog and vvp for simulation, Verilator for lint and Yosys for generic synthesis and a bounded SAT check. The script also recognizes yowasp-yosys and a relocatable Windows Icarus installation with IVL_ROOT set to its lib/ivl directory. External tool installation and cached compilation products are outside the deliverable.

## Digital logic and test stimuli

The [normative circuit](CONTROLLER.md) has two Python transition functions in [controller.py](../d15/controller.py). Both take a State and Inputs, plus tick and rst_n. Inputs reject malformed integers at construction. A representable bad sample reaches the fault rule on an accepted tick. A synchronous reset wins over a missing tick. Every output retains its previous value on other idle edges.

The independent arithmetic representations can be compared without interpreting internal waveforms. The reference uses the upper bound on optional credits implied by taking S minus each reservation term. Its two limits are max(S − D, floor(S/4)) and N×S − D. The latter must be nonnegative to issue a grant. The fixed model constructs the reserved foreground credits explicitly. Its 3S+3 numerator reaches 196,608 and fits 18 bits. The maximum product 255×65,535 = 16,711,425 fits 24 bits. Demand comparisons use 32 bits. A grant shifted left three requires 19 bits in the general case. The verification sum widens to 20 bits.

The RTL uses the equivalent slack form to remove the tripling datapath. It guards each subtraction, widens operands, compares temperature as signed and uses the next HOLD decision for the grant. Recovery count 7 followed by a qualifying tick goes directly to zero. The only sequential logic updates on a rising edge.

| Ports or internal register | Type | Meaning |
|---|---|---|
| clk_i, rst_ni, tick_i | input 1 each | Clock, synchronous active-low reset, transaction enable |
| valid_i, age_ms_i | input 1, u8 | Coherence flag and oldest sample age in ms |
| temp_dC_i | input s16 | Tenths of a degree Celsius |
| B_i, H_i | input u16 each | Predicted gross and protected credits |
| D_i, N_i | input u32, u8 | Critical demand and whole epochs remaining |
| Q_i | input u16 | Eligible optional backlog |
| cap_uJ_i, base_uJ_i | input u16 each | Per-epoch rail target and forecast before AI |
| grant_o | output u16 | Permitted optional credits |
| hold_o, reduce_o | output 1 each | Thermal or fault latch and demand-reduction request |
| fault_o, infeasible_o, over_o | output 1 each | Sample failure, impossible forecast and excessive base |
| cool_q | internal u3 | Consecutive qualifying ticks, observed in simulation |

[vectors.py](../d15/vectors.py) checks each directed row directly and via reset plus 0–8 cool preamble ticks. The exporter adds an extended idle block, simultaneous reset and idle, then a deterministic stream. Every line is one edge, signed decimal temperature and unsigned decimal for the other fields, no header.

```text
rst_n tick valid age_ms temp_dC B H D N Q cap_uJ base_uJ grant hold cool reduce fault infeasible over
```

The 10,000 requested random edges follow 325 setup and directed edges. See [self-checking simulation](../verification/tb_d15_admit.sv), [formal wrapper](../verification/formal.sv), [synthesis](../rtl/synth.ys) and [test report](../reviews/TESTS.md). A missing-tick watchdog, CDC, device protection and actual reset distribution require separate integration.

## Time and service

[trace.py](../d15/trace.py) defines the synthetic input. [sim.py](../d15/sim.py) consumes it without mutating the input. Each replay starts in HOLD. A 65,536-byte credit counts read or write traffic once. At 8,533 MT/s, 128 bits and 65% gross efficiency, floor(8,533 × 1,000 × 128 × 65 / (8 × 100 × 65,536)) = 1,354 credits/ms. The 7,456 remaining bytes are discarded for that epoch. H reserves 64 more credits for protected traffic excluded from the efficiency loss. Nominal usable service is 1,290. No individual small DRAM accesses are rounded into credits.

1. Keep separate ready lists. Release jobs at integer thirds of a millisecond before service in that slice. Sort foreground by absolute deadline, release, ID and AI by release, ID. Frame and render periods of 50 and 100 thirds preserve exact 60 and 30 Hz phase. Record completion at slice end. A job finishing at its deadline succeeds.
2. At integer ms, sample only currently ready demand. F is the total ready foreground backlog. When occupied, form D as the greater of F and the predicted total minus credits already served for the head job. Use nearest-rank p90 over the last eight completed foreground jobs in this single-class trace, with a cold prior of 11,500 or 23,000 credits. Multiply that total by (100 + demand_pct)/100 and round down before subtracting. Saturate to u32. Set D to zero if no job is ready. Clip Q to u16 without truncating the underlying backlog.
3. Determine the remaining time to the head deadline, or the next periodic boundary on idle. With zero extra guard, floor whole epochs including now. At less than one whole epoch, advance by the minimum number of periods to recover a whole planning window, saturating N at 255. Keep the original job deadline unchanged for scoring. Backlogged demand remains in F. This is a phase convention, with possible optimistic slack on overdue work. An actual N=0 input to the circuit faults.
4. Predict S from the previous observed A, starting at nominal. Multiply by (100 + supply_pct)/100, floor and clip so B=S+H fits. S and D perturbations are multipliers on causal estimates, so realized errors can differ. Temperature, energy and validity then feed the guards. All active policies use the same circuit fault, infeasibility, budget and thermal rules.
5. Observe actual post-overhead A only after deciding. Slice k=0,1,2 gets floor((k+1)A/3) − floor(kA/3) credits. Schedule ready foreground first within an epoch allowance of A−grant when A≥S, or A on shortfall. Use each slice’s remaining room for ready AI up to the residual grant. An unused slice cannot serve a later arrival. This gives full-epoch service per contract for initially ready work and preserves physical capacity on fractional releases. No AI issued before its grant. All unserved work carries forward.
6. Denied service means Q positive at tick start and zero actual AI service that ms. One stall fires when the consecutive count reaches 100. This is queue-level starvation. A later [per-job audit](../reviews/JOB-TEST.md) found missed individual waits. Use the [additional monitor](../results/monitor/README.md) to report them. A flag never overrides a guard.
7. Keep the full window, then drain until all jobs finish or the configured cutoff arrives. Count every unfinished or late foreground job once. p99 uses rank ceil(0.99 n), one-based, on completed foreground release-to-finish latencies, including drain. Flag incomplete runs as ineligible. Count AI progress before drain and energy through the last full charged epoch.

### Policy differences

| Policy | Optional capacity before Q and energy clipping |
|---|---|
| fg | AI jobs excluded, latency control only |
| fixed | floor(S/4), even when foreground is idle |
| greedy | S |
| floor | S − min(D, ceil(3S/4)) |
| d15 | The floor policy limited further by remaining deadline slack |

The default D15 arm uses the fixed-width function directly. At 4 or 16 µJ/credit only the model changes, using the new cost in both admission and actual service energy. The RTL always uses 8. Idle foreground creates a structural opportunity against fixed. Compare with floor and greedy to isolate whether the deadline term helps.

## Power and heat assumptions

All values are synthetic. Each rail watt over 1 ms supplies 1,000 µJ. Forecast and actual loads share this ledger, counted once each within their respective calculation.

| Term | µJ per epoch | Scope |
|---|---:|---|
| Nondeferrable fixed | 3,500 | Includes 1,000 attributed to DRAM |
| Leakage L(T) | round(500 exp((T−60)/40)) | Uncalibrated temperature feedback, °C |
| Foreground dynamic | 5 per credit | Includes traffic and compute |
| Optional dynamic | 8 per credit nominal | Includes traffic and compute |
| Auxiliary | 0–1,500 | Discretionary load that can be shed immediately |

At epoch start a temperature sample delayed by one ms by default supplies the forecast. Use the initial value during pipeline fill. Quantize tenths with ties to even for the circuit. The software estimator uses the delayed continuous temperature. Predicted nondeferrable load is 3,500 + L(sample) + 5 min(S,D). A synthetic governor saturates the auxiliary request to the room left below cap and 1,500, floored at zero. This assumes zero extra actuator delay. Base is the sum, clipped to u16. No governor lowers real voltage or frequency. If the base still exceeds cap, reduce is advisory only.

Actual energy is 3,500 + L(current junction) + auxiliary + 5 × foreground served + cost × AI served. It can exceed cap on forecast error and fractional arrivals. Report every such epoch. The simple governor may change auxiliary energy across policies. Treat it as disposable load, with no measured quality or useful service attached. Equal-work comparisons require matching both requested traffic classes.

[thermal.py](../d15/thermal.py) implements the exact one-node exponential and a simultaneous forward Euler junction/spreader step. For each 0.001 s step, set spreader power to 1 W and junction power to total µJ / 1,000 − 1 W. Rjs=0.45 K/W, Rsa=R−0.45 K/W, Cj=1.5 J/K and Cs=10.5 J/K. The conservative step check requires dt ≤ min(Rjs Cj, Cs/(1/Rjs + 1/Rsa)). Store both end temperatures. A 90 °C end-of-step shutdown flag is a hypothetical request only. The model continues to expose rejected conditions. See the [independent physics calculations](../reviews/PHYSICS.md) and [equations](RESEARCH.md). No acoustic or silicon result follows.

## Evidence and reproduction schema

The [single-trace bundle](../results/mixed/README.md) contains complete raw rows. UTF-8, LF, comma-delimited CSV with headers and canonical compact sorted JSON keep outputs stable. SHA-256 covers canonical exogenous inputs including the final LF. Configurations must supply a scenario. Other values resolve from the generator’s defaults and variants. Unknown keys, unrepresentable fields and missing trace data raise ValueError.

| File | Fields and interpretation |
|---|---|
| trace.json | seed, resolved config, jobs and one supply record per ms through potential drain. A counts usable credits, valid and age_ms describe sample health. |
| events.csv | policy, zero-based ms, window flag, fg_requested and ai_requested for new work anywhere in this epoch, F and ready_ai at tick start, clipped Q, forecast B/H/S/D/N, actual A, signed remain3 before phase roll, valid, age_ms and temp_dC. |
| events.csv, continued | cap_uJ, base_uJ, grant and registered state fields, fg_served, ai_served, partial_fg, wasted capacity, actual energy_uJ, aux_uJ, leak_uJ, predicted_leak_uJ, over_actual, denied streak, stall onset, end Tj_C/Ts_C and shutdown. partial_fg counts FG service in slices before a fractional deadline visible at tick start or from a fractional FG release through epoch end, counting their union once. |
| jobs.csv | policy, id, kind, release3, deadline3 (blank for AI), credits, left and done3 (blank if unfinished). Divide time fields ending in 3 by three for milliseconds. |
| metrics.csv | One row per case and policy. Service, grants and energy include drain unless named ai_window or window_uJ. Peak °C includes the initial junction temperature. |
| summary.json | Same metrics and model revision, configurations, input hashes, seed and evidence label. The special cold_prior jobs are included explicitly. |

The [development bundle](../results/dev/README.md) and [sweep](../results/sweep/README.md) retain compact metrics. Recreate individual raw records offline using the following Python from the repository root.

```python
from pathlib import Path
from d15.report import workloads, table
from d15.sim import run

for mode, case in [('dev', 'cold_prior'), ('sweep', 'bus_bits_64')]:
    trace = next(t for name, t in workloads(mode, None, 42) if name == case)
    replay = run(trace, 'd15')
    for key in ('jobs', 'events'):
        table(Path(f'{case}-{key}.csv'), replay[key])
```

## Development findings and corrections

These are **simulations on seed 42**. See the [frozen plan](../reviews/PLAN.md) for the separate evaluation. Development includes 17 × 5 runs and 29 × 5 sensitivity runs. The single mixed replay duplicates the corresponding development case. The nominal sweep row includes the reference level for each parameter. The sweep uses one-variable changes and four explicit interactions, plus an independent [ungated grid](../results/sweep/ungated.csv) with no feedback. These are not independent statistical replicates.

* **A forecast budget can fail in service.** In [mixed events](../results/mixed/events.csv), policy d15, ms 433 starts with F=D=0. The forecast is 5,502 + 8 × 1,187 = 14,998 µJ. A job arrives one third of a millisecond later. It receives 167 credits, adding 835 µJ for an actual 15,833 µJ. D15 exceeds target on 24 epochs. Fixed has zero. Test a causal reserve for the next fractional boundary and account for its throughput cost.
* **Floor alone can tie.** In mixed, floor and D15 both finish 470,458 AI credits in the window, miss no deadlines and have p99 of 16⅓ ms. Their one-µJ modeled energy difference carries no practical physical significance. In alternating, floor misses 10 deadlines and D15 misses zero, but floor serves 63 more AI credits. Demand shape changes the value of the extra term.
* **A smaller policy can win.** The exploratory cold_prior fixture releases 850 FG and 322 AI credits at ms 7 after reset. The first 11,500-credit demand prior leaves 9 × 1,290 − 11,500 = 110 credits. Fixed admits 322. Both foreground jobs finish in ⅔ ms. D15 drains one extra ms, spending 56,326 versus 50,826 µJ. This deliberately short challenge isolates cold-start error.
* **Pressure and heat matter.** Changing only the bus to 64 bits gives 58/60 foreground misses and 3,517 AI credits on D15. At 8 W, D15 reports 568 actual overrun epochs through drain. The hot_thin interaction leaves 470,458 AI credits undone. The long_render case leaves 738,254 AI credits unfinished on fixed. Do not compute gains on these incomplete pairs.
* **A logging defect was corrected before validation.** A foreground release at time 100 thirds in epoch 33 can use two remaining slices of 430 credits. The initial partial counter counted only the first. Engineering and Testing identified the discrepancy. The counter now includes later slices as well. This changed the diagnostic from 430 to 860 without changing queue service. The regression lives in [test_sim.py](../tests/test_sim.py).

The model abstracts away bank conflicts, preemption delay, operating-system jitter and accelerator synchronization. Total served credits cannot establish token throughput, application responsiveness or display output. The most discriminating next comparison is a policy with idle share reclamation and a causal guard against partial-epoch energy, replayed on fresh traces with observed demand and arbitration delay.
