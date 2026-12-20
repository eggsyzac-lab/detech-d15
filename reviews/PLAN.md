# D15-01 · Frozen experiment plan

**20 December 2026 · Protocol 1 · Synthetic replay.** Locked before comparative runs. The check file [plan.sha256](plan.sha256) binds this protocol, the [validation procedure](../validation/PROTOCOL.md), pre-comparison challenges, traces, seeds and packet constraints. The generator is bound by its output hashes. The separate implementation freeze identifies executable code. No tuning on validation seeds. Any future change to the decision rule needs a new prospective campaign.

## Question and decision

Can a deadline reserve, energy gate and thermal latch admit more optional DRAM work than a fixed share without worsening the foreground or the cost of finishing both queues? The null for this engineering screen is failure of any required criterion. A pass requires **each** of five mixed and five render pairs to meet every gate below. Five noisy pairs are a mandatory, separately reported stress test. No averaging away failures. The [seed file](../validation/seeds.json) and [full input digests](../validation/traces.json) are held out from development. Only Validation runs these comparisons. Development uses 42.

| Measure | Frozen criterion per pair |
|---|---|
| Eligibility | Same exogenous trace, same total requested work, all jobs finished through drain, positive fixed AI service in the window, foreground present |
| AI progress | D15 actually serves at least 1.10 times fixed credits in the 1,000 ms window |
| Foreground tail | p99 latency no more than 1.05 times fixed |
| Deadline miss fraction | D15 minus fixed at most 0.005 absolute |
| Equal-work energy | D15 idle-inclusive logic + DRAM µJ through drain no higher |
| Correctness | All required safety properties pass. Every continuous denial streak reaching 100 ms is reported. An actual rail overrun must be disclosed separately. |

No relative gains for ineligible pairs. Record each failure and descriptive median and range across eligible pairs, no population inference. Evidence labels follow the [test plan](../docs/TEST-PLAN.md). Pending gates cannot qualify as wins.

## Traces and units

* Each integer controller epoch is 1 ms. A transfer credit is 65,536 bytes, read or write. One watt for one epoch is 1,000 µJ. A time field ending in 3 counts thirds of a millisecond. Periods are 50 thirds for synthetic frames, 100 for render tiles. Absolute phase never resets at the next integer boundary.
* The [generator](../d15/trace.py) defines uniform inclusive integer distributions with isolated seeded pseudorandom streams per trace. Mixed frames request 7,000–17,000 credits and render tiles 21,000–38,500. Noisy frames request 4,500–20,000 and arrive 0–10 thirds late without extending the deadline. Each stochastic scenario requests 20,000–27,000 AI credits every 50 ms. Actual post-overhead capacity fluctuates by epoch at 88–105% of nominal usable service, or 50–105% for noisy.
* Common initial assumptions are 15 W, 35 °C inlet, 60/55 °C junction/spreader, 3 K/W, 128 bits at 8,533 MT/s, 65% gross efficiency and a separate 64-credit protected load. The efficiency excludes that reservation. Sensor delay is 1 ms and the AI cost is 8 µJ per served credit. All policies start in HOLD. No real sensor, frequency or voltage control.
* The measured interval is [0, 1,000) ms. No new jobs in drain. Stop at the later of window end and the end of the last active epoch, with a hard cutoff at 3,000 ms. Drain uses nominal service. Charge full epochs. Track unfinished jobs even if late. Use all foreground releases, including those finishing in drain. Equality at the deadline is on time. Count each late or unfinished job once. For completed jobs take the one-based order statistic ceil(0.99 × n) of completion minus release. Incomplete runs remain ineligible. The primary 30- and 60-job tails both equal the maximum.
* Prioritize ready foreground by (absolute deadline, release, ID) and AI by (release, ID). Ties at a subslot include the new arrival before service. A fractional release cannot affect the earlier tick. No service before release. Carry overdue work. Floor the current remaining window to full epochs with zero added guard time, roll the phase at fractional expiry and log partial service. On actual shortfall prioritize foreground. Report wasted service. No future supply or unreleased work in the forecast.

## Controller and baselines

The [circuit contract](../docs/CONTROLLER.md) controls reset, missing ticks, signed temperature, diagnostics and arithmetic. Use current ready demand and a causal trailing p90 of up to eight completed jobs with work already served removed. Use previous observed supply with a nominal start. Forecast stresses and alternate energy costs apply only in model experiments. RTL cost remains eight. No policy uses a future oracle.

Five policies share arrivals, physical supply and initial conditions. Foreground-only excludes AI and is a latency control. Active competitors share invalidity, HOLD, infeasibility and energy guards, and clip to ready Q. Fixed caps AI at floor(S/4) even on idle foreground. Greedy permits up to S. Floor-only keeps the 75% foreground rule without the deadline term. D15 adds the required-now term. Different service histories may alter temperature and predicted energy. A grant is a ceiling.

## Minimum evidence

Input rows carry configuration, seed, job ID, kind, release3, deadline3, credits and per-epoch supply A, validity and age. Event rows include ms, window flag, new requests, ready F and Q, forecast B/H/S/D/N, actual A, temperature, energy forecast and cap, grant, diagnostics, foreground and AI service, waste, consecutive denials, stall flag and actual modeled µJ. Final job rows include completion and residuals. [Implementation notes](../docs/IMPLEMENTATION.md) describe encodings.

Require 20 unmodified vectors from initial and reachable states, independent small-state enumeration, at least 10,000 differential transitions, temporary mutations, queue/thermal checks, repeat hashes and a changed-future prefix test. Check RTL only after the reference passes. Keep simulated transfers separate from display events, tokens, watts measured on silicon or device compatibility.

Development adds constant service, cold and hot starts, collapse, late bursts, recovery and lockout, intermittent AI, dropout, blocked supply, alternating pressure, saturation and long render. Use one-variable power, temperature, thermal resistance, bus, efficiency, cost, demand and supply errors plus named interactions. These probes and the [adversarial fixture](challenges/overprediction.csv) explain mechanisms. They cannot rescue a failed primary pair.
