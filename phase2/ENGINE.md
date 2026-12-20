# D15-02 dispatch and event contract

The [software engine](engine.py) reuses the [D15-01 input format and thermal equations](../docs/IMPLEMENTATION.md). It assumes a new control point that can refuse both kinds of work immediately, including foreground transfers. The original [controller](../docs/CONTROLLER.md) grants only optional traffic. Keep unmodified D15-01 separate from all matched controls.

## Local example

Run this Python at the repository root. Changing the scenario to staged generates two foreground releases per deadline. The engine scores individual segments. The [evaluation plan](PLAN.md) groups them into frames for reporting.

```python
from phase2.workloads import generate
from phase2.engine import run, spend

trace = generate('mixed', 42)
result = run(trace, 'd15_02')
print(result['metrics'])
print(spend(1000, 6999, 600, 500))  # (600, 400, 799)
```

## Service order

1. At the start of each millisecond accept eligible arrivals, sample delayed temperature and use the previous observed service plus the D15-01 demand predictor and phase roll. The common digital guard retains HOLD through the first seven qualifying ticks. No AI during HOLD, invalid samples, impossible predicted demand or excessive forecast base. The thermal and diagnostic state updates once per ms. A newly arrived job inside the epoch cannot change that decision retroactively.
2. Charge 3,500 µJ, actual modeled leakage and forecast-clamped auxiliary load once. Shed any remaining discretionary auxiliary amount exceeding actual headroom. Leakage is round(500 exp((Tj−60)/40)) µJ. If fixed demand plus leakage alone exceeds the cap, retain the excess, flag impossible_base and issue no work. All policies assume immediate knowledge of this ledger even while the thermal guard uses a delayed sample.
3. Within each of three equal subslots first add new releases. Choose foreground jobs by earliest deadline, release and ID. The supply adapter apportions A into floor((k+1)A/3) − floor(kA/3) for k=0,1,2. Only the amount currently available reaches the arbiter. Predictions use no future arrivals or future supply. The adapter assumes piecewise uniform service inside the millisecond. No modeled operation remains in flight across slices.
4. Form policy-limited requests. The public function `spend(available, room_uJ, fg_request, ai_request, *, cost_uJ=8)` takes nonnegative integers and positive AI cost. It serves the minimum of foreground request, capacity and floor(room/5), then the minimum of AI request, remaining capacity and floor(remaining room/cost). It returns foreground credits, AI credits and unspent µJ. Charging occurs at dispatch. Every issued credit is consumed immediately in this model. This constrains integrated energy per millisecond only. Sensor or actuation delay, uncontrolled accesses and uncertain costs could defeat the bound in hardware.
5. Update each AI job after every slice, including during faults, hot starts, blocked service and drain. Record completion at slice end. Update junction and spreader once per ms from actual rail energy. A shutdown request remains a logged flag.

### Scheduling differences

* **fg** omits AI. **priority** fills residual capacity with AI after foreground.
* **fixed**, **floor** and **d15** use the corresponding D15-01 epoch grant as a ceiling, apportioned across three slices by the same floor-difference rule. They reserve the current grant share unless actual capacity falls below the predicted share, when foreground goes first. Unused shares expire. **reclaim** starts with the fixed reservation and additionally admits AI from residual slots. These are matched dispatch variants. The historical implementation uses an epoch-wide allowance.
* **d15_02** and **fifo** can reserve up to one eighth of currently available slots for AI when foreground is waiting and supply meets its predicted slice. Leave one full forecast epoch as a margin. Bound the reservation by max(0, (N−1)S − floor(kS/3) − ready foreground), and by ready AI. Reclaim residual slots. Protect 5 µJ per credit of still-ready foreground up to the remaining predicted supply this epoch before spending on AI. Only current foreground is known. A later surprise release may wait when the ledger is depleted.

### Per-job accounting

Use FIFO order by release then ID. All active policies except **fifo** first offer up to 64 credits per job waiting at least 96 thirds (32 ms) since release or its last cumulative 64-credit milestone. Serve longest waits first and break ties by FIFO. Spend the balance in FIFO order. A rescued job may receive further FIFO credits in the same slice. Sum all its allocation entries. Rescue redistributes existing grants and cannot override a guard.

A zero-service wait resets on any delivered credit. A weak-progress wait resets on crossing a cumulative multiple of 64 or finishing. The service slice that breaks a wait contributes no denied time. Emit one ID alert on reaching 300 consecutive waiting thirds for either clock. Independently count every rolling 300-slice window ending with the job still pending and fewer than 64 credits delivered. A successful alert does not establish sufficient service. Check actual completions, fraction served and unresolved work.

## Raw return values

`run(trace, policy, *, horizon_ms=None)` returns four fields. The input is read-only. Time fields ending in 3 use thirds of a millisecond. Credits are 65,536 bytes. A missing time is null.

| Field | Meaning |
|---|---|
| events | One row per ms. [D15-01 fields](../docs/IMPLEMENTATION.md) plus impossible_base, job_stalls and weak_stalls. Grant sums the issued slice grants. A fractional release can make the aggregate larger than Q sampled at the epoch boundary. |
| slices | ms, k and start t3, current available, ready_fg and ready_ai, policy-limited fg_request and ai_request, AI grant, fg_served and ai_served, and blocked for the common AI inhibit. energy_before_uJ and energy_after_uJ are charged totals within this epoch, room_uJ is nonnegative remaining room before dispatch. |
| slices, per job | fg_alloc and ai_alloc contain ordered [ID, credits] pairs. job_alerts and weak_alerts list affected AI IDs at end t3+1. |
| jobs | Original fields plus left, first3 and done3 (end of first and final service), window_served. AI diagnostics include max_gap3, max_weak3, job_stalls, weak_stalls, min_100ms (minimum credits across eligible rolling windows, null if none) and underserved_windows. These diagnostics do not apply to foreground. |
| metrics | D15-01 segment metrics plus work_ms and work_uJ through the full window and last completion or cutoff. Counts include impossible_base, job_stalls, weak_stalls, underserved_windows, ai_done_window and maximum wait fields. excess_uJ and max_excess_uJ report actual rail excess. |

The default stops after the window and drain up to the cutoff. An optional horizon_ms between window and cutoff imposes a minimum duration, including any terminal idle thermal replay in energy_uJ. This optional replay differs from the plan’s separate constant 5,500 µJ/ms common-horizon sensitivity. Incomplete work cannot qualify as equal-work energy evidence.

## Development checks

Synthetic seed 42, same input per policy. Mixed completed all 470,458 AI credits in both historical and candidate windows. Candidate p99 fell from 16⅓ to 14⅔ ms while energy rose by 75 µJ. Priority finished the same work for 14 µJ less than the candidate. Render candidate served 389,250 versus 380,482 historical credits, with zero foreground misses and 38,358 µJ less energy. Switching candidate rescue to FIFO produced seven job alerts on render. Hot restart retained 20 pending AI jobs and reported 20 job alerts. These development examples illustrate failure modes. They do not establish a general improvement.
