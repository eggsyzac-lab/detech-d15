# Verification record · D15-01

**20 December 2026 · Testing agent · software tests and RTL simulation.** I wrote [the controller tests](../tests/test_controller.py) from the [contract](../docs/CONTROLLER.md) and public API before inspecting the implementation. Their SHA-256 was `5b4d87a59b4916367e9bd8f45b8187151964b5f40c72c6fc344fe2489d79b168` at the initial passing run. The five controller tests passed before RTL development. My first full run after the regression fix passed **18/18** on Windows 11 build 22631, CPython 3.14.6. These are synthetic software checks. No hardware or OS driver was tested.

## Reproduce at the repository root

```text
python -B -m unittest discover -s tests -p test_controller.py -v
python -B verification/mutations.py
python -B -m unittest discover -s tests -v
python -m d15 export --out build/vectors.txt --seed 42 --count 10000
iverilog -g2012 -Wall -s tb_d15_admit -o build/d15.vvp rtl/d15_admit.sv verification/tb_d15_admit.sv
vvp build/d15.vvp +VECTORS=build/vectors.txt
yosys -s verification/formal.ys
```

The HDL commands assume installed tools. For the relocated MSYS2 package, my first Icarus invocation lacked its helper directory. The `-B` argument required Windows backslashes. VVP also needed `-M -` to suppress its compiled-in search path. I used the following equivalent invocation with local scratch paths and the package bin directory on PATH.

```powershell
python -B -c "from d15.vectors import export; print(export('../../work/testing_vectors.txt',42,10000))"
iverilog -B ..\..\work\hdl\ucrt64\lib\ivl -g2012 -Wall -s tb_d15_admit -o ..\..\work\testing_hdl.vvp rtl/d15_admit.sv verification/tb_d15_admit.sv
vvp -M - ../../work/testing_hdl.vvp +VECTORS=../../work/testing_vectors.txt
```

## Controller findings

| Claim | Evidence and result | Verdict |
|---|---|---|
| Directed behavior | All 20 supplied rows passed in both models, directly and through reset plus legal recovery preambles. | Supported |
| Feasible optional service | 10,368 small cases. For each candidate grant g from 0 to Q, test `a=S−g ≥ 0`, `a≥D or 4a≥3S`, `a+(N−1)S≥D` and `8g≤cap−base`. Take the largest feasible g, or zero on an empty set. All matched. | Supported |
| Transition behavior | 20,000 transitions with seed 857345, comprising 17,880 accepted ticks, 557 resets and 1,563 idle edges. Of the accepted ticks 6,657 faulted, 1,684 were infeasible, 1,652 were over budget and 2,617 granted service. Categories may overlap. No mismatches. | Supported |
| Safety under arbitrary hardware faults | Fault and reset handling, age, signed temperature, thresholds and missing ticks were exercised. No independent emergency protection or missing-tick watchdog was built. | Not run |

The seeded oracle computes optional slack as `min(Q, N×S−D, max(S−D, floor(S/4)), floor((cap−base)/8))` under the guard rules. On later inspection the mathematical implementation used the same identity, so this alone cannot exclude a shared algebra error. The exhaustive feasible-grant loop uses the inequalities above and the supplied vectors give distinct checks. It covers S=0…8, N=1…4, D=0…NS+1, Q in {0,1,3,9} and surplus in {−1,0,7,8,17,72} µJ. Seeded cases additionally include extreme encoded values. Malformed encodings are rejected before simulation. A representable cap of zero or N of zero faults on an accepted tick.

A 16-bit S makes 3S+3 at most 196,608 (18 bits), NS at most 16,711,425 (24 bits), and 8g at most 524,280 (19 bits). Adding a 16-bit base gives at most 589,815 (20 bits). D can reach 4,294,967,295, so the comparison and guarded subtraction need 32 bits. The RTL uses slack and a right shift to avoid the tripling path. Encoded counter values stop at 7. The next valid cool tick releases and clears.

### Mutation checks

The [runner](../verification/mutations.py) creates and removes a fresh isolated temporary tree per variant. The unchanged baseline passed. **Both defects were detected**, each by three tests. No surviving mutation in this pair. These minimal witness states were also confirmed directly on in-memory variants. In both examples set valid=1, age=0, temperature=0, H=D=base=0, reset inactive and tick enabled.

| Injected failure in fixed model | Minimal witness and observed effect | Detecting tests |
|---|---|---|
| Release when prior count equals 6 | Held at count 6, B=Q=0, N=1, cap=1. Should stay held at 7. Instead it released. | Idle/interruption, directed vectors, seeded stream at step 6 |
| Wrap the negative demand difference to 32 bits | RUN, B=1, Q=1, N=2, cap=8. The subtraction 0−1 wrapped. Expected grant 1, got 0. | Exhaustive enumeration, directed vectors, seeded stream at step 2374 |

Both step indices are zero-based at seed 857345. The mutation set does not establish universal defect detection.

## Replay and thermal checks

[Service tests](../tests/test_sim.py) exercise shared guards, all five policies, oversubscription, delayed arrivals, ties, exact and late completions, finite drain, saturated Q, shortfall, fault recovery, 100 ms stalls, shutdown flags, rail overruns, conservation, path names with spaces, malformed traces and deterministic exports. Future input changes leave the observed prefix unchanged. The benchmark-independent [validation procedure](../validation/PROTOCOL.md) separately checks held-out traces.

* **Logging defect corrected.** A 34 ms constant trace with one 2,000-credit foreground job released at time 100 thirds and due at 150 thirds initially recorded only 430 of 860 credits as partial. The second available slice was omitted. Engineering fixed the logger to include the remaining slices after a fractional foreground arrival. The regression test now passes. Actual service was already 860.
* **Test defect corrected.** The first causality test doubled demand released at exactly 50 ms, then incorrectly expected identical predictions at 50 ms. The output changed from 11,500 to 23,000 as it should. The corrected test changes arrivals strictly later and physical supply beginning at 50 ms. Earlier events and the 50 ms decision match.
* **Thermal equations supported numerically.** [Physics tests](../tests/test_physics.py) check the six power sums, all 36 steady cases, decimal bandwidth and binary cache units. The one-node step at 10 s gives 76.063371790 °C within 1e−10 K. Against the [independent analytic modes](physics/modes.csv) at 1 s the two-node maximum error at 2, 1 and 0.5 ms steps was 0.0004281, 0.0002140 and 0.0001070 K. Halving steps approximately halved error. The 1 ms result passed the 0.001 K tolerance. Per-step energy residuals met 1e−12 J and the unstable 1 s step was rejected. These checks establish numerical agreement on the specified problem. Physical parameters remain uncalibrated.

## RTL replay

**Supported · observed simulation.** [Icarus replay](../results/hdl/replay.log) agreed with an independent rerun of the [testbench](../verification/tb_d15_admit.sv). Icarus 13.0 compiled with `-Wall` without design warnings. All 10,325 edges agreed, comprising 9,545 accepted, 66 reset and 714 idle edges. The seed-42 exported vector SHA-256 was `dbdd5ca21076b8cd8da97ff3b30ccc27ce51be9480dc51c09737299036b883b2`. Comparisons included the internal cool counter, flags, idle retention and immediate grant invariants. Simulator delay units only sequence inputs and samples. They do not indicate achievable clock timing.

## Bounded formal checks

**Supported · Yosys 0.72 bounded SAT.** The lead ran [the script](../verification/formal.ys) with the [formal wrapper](../verification/formal.sv). The [tool log](../results/hdl/check.log) records success with 16,726 variables and 47,036 clauses. The first attempt formed a second equivalent multiplier across registers and did not return a result within the initial time allowance. The revised wrapper captures the full product at the same edge as the DUT and uses the equivalent feasible bound g ≤ NS−D. This enables shared arithmetic. The proof relies on the encoded multiplier semantics. The simulation testbench separately checks deadline capacity.

The bound is two SAT steps, covering **one registered transition** from arbitrary prior DUT state. Inputs are unconstrained two-state synchronous values. Only the wrapper sample marker initializes to zero. After a sampled reset the numerical outputs and flags must match reset. After an accepted edge the checks cover fault detection and diagnostics, denial, queue and usable service limits, conditional budget and deadline capacity. Missing ticks and multicycle recovery are covered by directed and seeded replay. This is neither an induction proof nor verification of the predictor, sensors, physical timing or power.
