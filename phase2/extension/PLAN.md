# Rolling service follow-up · 20 December 2026

This separate experiment was prompted by 37 deficient rolling windows on three noisy workloads and a 128-credit split-service counterexample. The main experiment stays frozen at 365babc, including each negative finding. Do not choose thresholds or a winner using the new outcomes.

## Proposed correction

Keep the 32 ms trigger and 64 credits. Replace the single tranche age with the ages of the last 64 individual service credits. Pay the oldest eligible credit first, with FIFO ties. A partial transfer can retire only that many old credits. Issue any remaining transfers in FIFO order. Run as a downstream allocator on the fixed D15-02 dispatch stream, consuming only current arrivals and each current AI issue count. Conservation of each issue and all releases keeps total outstanding demand, grants, rail use and foreground service unchanged in this model. The extra allocator's implementation and energy costs are unknown.

## Independent inputs and gates

Validation reserved [12 new inputs](inputs.json), three each of mixed, render, noisy and staged. First produce these results. Then rerun the 20 previously observed inputs as regressions. Freeze code and rules before any follow-up policy comparison. Do not tune on either set. Check the split 42/43/43 witness separately.

On every trace require unchanged AI service per slice, no work before release, valid job IDs, exact completion of all work, no aligned budget excess and zero 300-third zero-service gaps. Require zero rolling intervals of 300 thirds with fewer than 64 credits ending with that job still pending. Count all intervals from release, including during drain. Record weak alerts on cumulative 64-credit milestones as a separate diagnostic. Report completed jobs at 1 second, worst completion and first-service delays, all failures and the number and size of any tail regressions. Equal per-slice totals cannot guarantee equal individual completion. Apply no substitution to prior comparisons. No universal progress guarantee is possible during lockout.
