# D15-01 | Background traffic admission circuit

**Proposed digital block. No RTL or silicon exists in this release.** Specification v0.1. The requirement is to bound optional work under explicit assumptions. A laptop user cannot add this block to a soldered processor. Hardware counters, scheduler hints and enforcement hooks are future integration work.

![Admission logic](../figures/controller.svg)

## The question

Does reserving predicted foreground transfers before issuing AI work improve delivered AI throughput at the same tail frame time and energy budget? Co-Cap [C5] and DASH [C6] already address related problems. The proposed experiment combines a simple deadline calculation with an incremental energy bound and a hot-state latch. It makes no claim of novelty.

In mixed mode, game traffic is foreground and inference is optional. In render-plus-AI mode, render tiles have the foreground deadline. In solo inference, classify required host/UI work as foreground. In render-only or game-only runs set the AI queue to zero. Do not imply this circuit accelerates those solo workloads.

## Interface

A synthetic epoch is 1 ms. One credit is 65,536 bytes of DRAM traffic, including reads and writes, aggregated above the memory controller. It is neither a physical burst length nor a token. The unit is deliberately coarse. Evaluate smaller quanta later. Each epoch provides a synchronized input tuple. An accepted tick is a rising edge with `tick_i=1`. Inputs sampled on that edge produce registered outputs just after the edge, applying to the epoch that starts there. At other edges hold state and outputs. A synchronous active-low reset dominates tick. Clear all numerical outputs, set `hold=1` and `reduce=1`, clear diagnostic flags and cool count on reset. No clock generation, PMIC writes, user memory access or emergency shutdown logic in this block.

| Signal | Encoding | Producer responsibility |
|---|---|---|
| valid | bit | All values coherent, in range and sensors trustworthy |
| age_ms | u8 | Saturating age of oldest contributing sample |
| temp_dC | signed 16 | Hottest sensor in tenths of a degree Celsius |
| B | u16 | Gross service credits this epoch, predicted sustainable under the current cap |
| H | u16 | Protected display, refresh and guard allowance in the same accounting, must not exceed B |
| D | u32 | Predicted remaining critical CPU + GPU credits due by deadline, including unserved queue |
| N | u8 | Whole service epochs remaining including this one. Zero means no usable window |
| Q | u16 | Optional AI backlog currently issuable in credits |
| cap_uJ | u16 | Energy target for this epoch, 1 to 20,000. 15 W over 1 ms gives 15,000 µJ |
| base_uJ | u16 | Forecast including all non-optional work and static overhead |
| grant | u16 out | Maximum optional credits that may be issued in this epoch |
| hold, reduce, fault, infeasible, over | bits out | Thermal inhibit, request lower demand, invalid sample, forecast miss, base exceeds cap |

Use a trusted counter interface or a replay file. Derive D from remaining queue plus a causal error-bounded forecast, never from future trace samples in reported runs. Predict N by flooring remaining time after a guard margin to complete epochs. Decrement time independently of service, recompute at each tick and explicitly record partially usable time. When a frame completes or its last full epoch expires, record the outcome, then roll to the next absolute deadline. Do not fabricate an invalid zero-window tick at each fractional boundary. Carry sub-millisecond phase forward. A genuine zero window is a fault. If foreground falls behind, retain backlog. H covers overhead only once. If B already excludes refresh, H must not subtract it a second time. Cap and base refer to logic plus DRAM at the rail outputs. AI cost includes compute and traffic. Do not count it again elsewhere.

## Bit-exact rule

1. Set fault when valid is false, age exceeds 2 ms, B < H, N = 0, or cap is outside its stated range. On fault, output zero grant, hold=reduce=fault=1, clear cool count, infeasible and over. No other calculation is required.
2. Start in HOLD. A valid temperature ≥800 immediately sets HOLD. While held, require eight consecutive accepted valid ticks ≤750 to release. Release and allow work on tick eight. The internal cool counter is 0 through 7 and clears on release and throughout RUN. Observe it in the testbench. Any warmer tick resets the count. In RUN, 751–799 retains RUN. A fault forces fresh recovery. A missing tick is not a watchdog. Integration requires a separate timeout and independent hardware protection.
3. On valid ticks take `S=B-H`. Let `floor_fg=min(D,(3*S+3)>>2)`, `required=max(0,D-(N-1)*S)` and `reserve=min(S,max(floor_fg,required))`. A constant future service S is assumed here. Under variable bandwidth, replay lower predictions and report misses. Set `infeasible=(D>N*S)`. Admission cannot repair an already impossible deadline.
4. Set `over=(base_uJ>cap_uJ)`. Compute `allow=max(0,cap_uJ-base_uJ)>>3`. This is integer division by an **assumed** 8 µJ per AI credit. That placeholder is roughly 122 pJ/byte including compute. It needs calibration for each kernel and power state.
5. Output `reduce=hold OR over OR infeasible` and `grant=0` when reduce is true. Otherwise output `min(Q,S-reserve,allow)`. On valid ticks diagnostic flags are evaluated even in HOLD. A request to reduce optional demand is advisory. If base alone is too high the outer policy must reduce it. Never boost a clock in response to infeasibility.
6. For replay distinguish F, the actual ready foreground queue, from D, the prediction. Let A be actual usable service after overhead. If A ≥ S, serve foreground up to min(F,A−grant). On unexpected shortfall A < S, prioritize foreground up to min(F,A). Then serve AI up to the minimum of grant, ready backlog and remaining actual capacity. Never pre-serve future arrivals. Unused optional capacity expires. The model must enforce actual availability, carry unserved work and track missing the final deadline. Grant is a limit, never evidence that bytes transferred. Record and display consecutive denied epochs. If a continuously backlogged AI job gets no service for 100 ms, report a stall to the supervisor. Never override a fault to fix starvation.

Use explicit zero extensions. At least 18 bits for 3S+3, 24 bits for N×S, 32 bits for comparisons against D, 19 for 8×grant and 20 for a general cost-plus-base sum. Use compare-before-subtract, widened intermediates, signed temperature comparisons and a saturating counter. Do not store the value eight in three bits. Fault and reset precedence are intentional. Avoid variable division. A design that needs multiple fabric cycles must preserve this external transaction behavior with a specified adapter.

### Worked transaction

With RUN, B=1,000, H=100, D=2,600, N=3, Q=300, cap=15,000 and base=14,000, S=900. The foreground floor is 675 and at least 800 are needed now. Only 100 credits fit after that reservation. The energy allowance is 125. Grant 100 credits, or 6.5536 MB, **for this millisecond**. Estimated use is 14,800 µJ. With D=2,701 the window can serve only 2,700. Deny AI and flag the miss risk. If every next epoch also has 900 available and demand stays accurate, the first transaction leaves enough capacity for exactly 1,800 later credits.

## Verification contract

- Read [directed vectors](../data/controller-vectors.csv) top to bottom. Each row starts in the specified prior state for independent checks. Drive that state through reset and valid preamble ticks for RTL. Additionally exercise contiguous streams, held ticks and reset mid-backlog.
- Assert zero grant on fault, hold, infeasible or over. For valid ticks grant ≤ Q, grant ≤ S and grant + reserve ≤ S. Whenever base ≤ cap and the sample is valid, base + 8×grant ≤ cap. Never assert that invariant for an excessive base. If D ≤ N×S then D − min(D,S−grant) ≤ (N−1)×S. This is a conditional capacity bound only.
- Differential test a clear reference versus fixed-width logic. Include max D, negative temperature, N=1, N=255, zero service, exactly-equal budget, age=2/3, threshold chatter, backpressure, simultaneous error flags and randomized resets. Verify each arithmetic width against value ranges. Store failing seeds.
- Compare against no AI, fixed 25% of S to AI, and unrestricted best effort. Match thermal and energy caps for every active competitor. Include an ablation removing only the deadline term. Keep the same arrivals, actual service, ambient, initial state and required AI work. Report completed tasks and leftover work, including post-trace drain. A policy that simply postpones work cannot claim energy savings.
- The 1 ms model cannot represent row-buffer locality, bank conflicts, preemption of an in-flight DMA or submillisecond jitter. The next step after falsification tests is shorter epochs with a queueing model and measured arbitration delay. Hardware blocks must have bounded outstanding transactions and domain-crossing review.
