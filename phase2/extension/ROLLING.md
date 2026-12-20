# Rolling service allocator

This exploratory [allocator](rolling.py) assigns a fixed, already issued AI service count to ready jobs. It cannot issue extra credits, move service between subslots or change the thermal state, rail ledger, foreground service or any admission guard. It leaves the original [D15-02 engine](../engine.py) untouched. Recompute job-level completion and wait statistics from these new allocations.

## Online contract

Create one `Allocator()` per replay. Call `step(t3, arrivals, count)` once per increasing nonnegative subslot start, including arrivals on zero-service subslots. Time is in thirds of a millisecond. Pass only AI jobs released at that time, in the original trace schema. Pass actual served AI credits as count. The result lists ordered [ID, amount] pairs, merging adjacent transfers to the same job. A job can appear more than once. Sum amounts by ID. A count exceeding the total pending demand raises an error before state changes.

Each new job starts with 64 timestamps equal to its release. Each credit delivered replaces the oldest timestamp with the current subslot end, including FIFO transfers. This keeps the queue sorted. While any oldest timestamp is at least 96 thirds (32 ms) old at subslot start, pay one credit to the job with the earliest such timestamp, breaking ties by release then ID. Repeat until the budget runs out or no timestamp qualifies. Pay the balance in FIFO order. Remove completed jobs immediately. A partial turn advances only the timestamps it actually pays.

This mechanism needs 64 timestamps per pending job and searches pending jobs per rescue credit. Those are software costs. The mechanism offers no guarantee of progress under insufficient service. Completing small or later jobs sooner can delay older jobs. Assess individual completion times, unfinished work and rolling service together.

## Constructed development check

Two simultaneous 1,000-credit jobs receive no service for 99 ms. In the next millisecond the three openings supply 42, 43 and 43 credits. The observed sequence was 42 to a, then 22 to a and 21 to b, then 43 to b. Each job received 64 credits. The remaining 1,872 credits cleared both pending balances in the accounting check. This is an allocator fixture with supplied counts, outside the physical service model.

Run the following Python from the repository root.

```python
from phase2.extension.rolling import Allocator

jobs = [dict(id=i, kind='ai', release3=0, deadline3=None, credits=1000)
        for i in ('b', 'a')]
a = Allocator()
assert a.step(0, jobs, 0) == []
for t in range(1, 297):
    assert a.step(t, [], 0) == []
got = [a.step(t, [], n) for t, n in enumerate([42, 43, 43], 297)]
assert got == [[['a', 42]], [['a', 22], ['b', 21]], [['b', 43]]]
assert a.step(300, [], 1872) == [['a', 936], ['b', 936]]

b = Allocator()
assert b.step(0, jobs, 64) == [['a', 64]]
assert b.step(96, [], 64) == [['b', 64]]
assert b.step(97, [], 64) == [['a', 64]]
for args in [(98, [], 2000), (98, jobs, 0), (97, [], 1)]:
    try:
        b.step(*args)
    except ValueError:
        continue
    raise AssertionError('malformed dispatch accepted')
assert b.step(98, [], 1808) == [['a', 872], ['b', 936]]
```

The second check confirms FIFO timestamp refresh, the inclusive 96-third boundary, rejection of excess counts, misdated repeat arrivals and non-increasing time, and full conservation after rejected dispatches. Both constructed checks passed before comparative runs.
