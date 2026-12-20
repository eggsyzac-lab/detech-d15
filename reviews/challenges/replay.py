"""Predeclared two-epoch challenge and exploratory development checks only.

From the repository root run python -m reviews.challenges.replay
"""
import csv
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from d15.controller import Inputs, State, fixed
from d15.report import workloads
from d15.sim import admit, run

HERE = Path(__file__).resolve().parent


def save(name, records):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, records[0].keys(), lineterminator='\n')
        w.writeheader()
        w.writerows(records)


def fixture():
    with (HERE / 'overprediction.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    x = Inputs(**{k: int(rows[0][k]) for k in Inputs.__annotations__})
    cool = replace(x, Q=0, D=0)
    start = fixed(State(), cool, rst_n=0)
    for _ in range(8):
        start = fixed(start, cool)
    assert not start.hold
    for case, demand, arrival in (
        ('overpredict', x.D, int(rows[0]['fg_arrival'])),
        ('accurate_light', 3, 3),
        ('accurate_heavy', 4, 4),
    ):
        for policy in ('fixed', 'floor', 'd15'):
            state = start
            fg = ai = 0
            for t, row in enumerate(rows):
                if t and not (fg or ai):
                    break
                fg += int(row['fg_arrival']) if t else arrival
                ai += int(row['ai_arrival'])
                y = Inputs(**{k: int(row[k]) for k in Inputs.__annotations__})
                # Carry any missed foreground into drain. One fresh epoch.
                y = replace(y, D=fg if t else demand, Q=min(ai, y.Q))
                state = admit(policy, state, y, 8)
                a = int(row['actual_usable'])
                assert a == y.B - y.H and not state.reduce
                # Independent accounting for these simultaneous arrivals.
                f = min(fg, a - state.grant)
                b = min(ai, state.grant, a - f)
                fg -= f
                ai -= b
                yield dict(case=case, policy=policy, phase=row['phase'], D=y.D,
                           fg_ready=f+fg, ai_ready=b+ai, grant=state.grant,
                           fg_served=f, ai_served=b, fg_left=fg, ai_left=ai,
                           missed_now=int(not t and fg > 0), energy_uJ=y.base_uJ+8*b)
            assert not (fg or ai)


def reclaim(policy, state, x, cost):
    # A single mux on the observed empty demand. Keep every shared guard.
    return admit('greedy' if x.D == 0 else 'fixed', state, x, cost)


def study():
    summaries, peaks, deltas = [], [], []
    for name, trace in workloads('dev', {}, 42):
        runs = {p: run(trace, p) for p in ('fixed', 'floor', 'd15')}
        # Exploratory treatment, restored before any other runs.
        with patch('d15.sim.admit', reclaim):
            runs['reclaim'] = run(trace, 'fixed')
        dm = runs['d15']['metrics']
        fm = runs['fixed']['metrics']
        for policy, result in runs.items():
            e, m = result['events'], result['metrics']
            peak = max(e, key=lambda r: r['energy_uJ'])
            summaries.append(dict(case=name, policy=policy, **{
                k: m[k] for k in ('ai_window', 'p99_ms', 'fg_misses', 'energy_uJ',
                                  'drain_ms', 'complete', 'over_epochs', 'max_denied')},
                peak_uJ=peak['energy_uJ'], max_excess_uJ=max(0, peak['energy_uJ']-peak['cap_uJ']),
                first_run_ms=next((r['ms'] for r in e if not r['hold']), None),
                first_stall_ms=next((r['ms'] for r in e if r['stall']), None),
                end_j_C=e[-1]['Tj_C']))
            for r in e:
                assert r['energy_uJ'] == (3500 + r['leak_uJ'] + r['aux_uJ']
                                          + 5*r['fg_served'] + 8*r['ai_served'])
                if name == 'mixed' and r['over_actual']:
                    peaks.append(dict(policy=policy, **r))
        floor, d15 = (runs[k]['events'] for k in ('floor','d15'))
        n = trace['config']['window_ms']
        shifts = [i for i in range(n) if floor[i]['grant'] != d15[i]['grant']]
        # Replay D15 with no new work through the fixed comparator's end.
        # The common horizon is sensitivity analysis, outside the frozen test.
        common = residual = break_even = None
        if dm['complete'] and fm['complete'] and dm['drain_ms'] <= fm['drain_ms']:
            extra_ms = fm['drain_ms'] - dm['drain_ms']
            horizon = n + fm['drain_ms']
            sim = dict(trace, config=dict(trace['config'], window_ms=horizon, drain_ms=0),
                       supply=trace['supply'][:horizon])
            longer = run(sim, 'd15')['events']
            assert [r['energy_uJ'] for r in longer[:len(d15)]] == [r['energy_uJ'] for r in d15]
            common = sum(r['energy_uJ'] for r in longer)
            residual = common - fm['energy_uJ']
            if extra_ms:
                break_even = round((fm['energy_uJ']-dm['energy_uJ']) / (1000*extra_ms), 6)
        deltas.append(dict(case=name, grant_diff_window_epochs=len(shifts),
                           first_diff_ms=shifts[0] if shifts else None,
                           common_d15_uJ=common, common_d15_minus_fixed_uJ=residual,
                           idle_break_even_W=break_even))
    save('development.csv', summaries)
    save('mixed_overruns.csv', peaks)
    save('sensitivity.csv', deltas)


if __name__ == '__main__':
    save('fixture_results.csv', list(fixture()))
    study()
