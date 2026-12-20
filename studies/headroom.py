"""Post hoc, development-only admission ceiling. Does not edit the candidate."""
from dataclasses import replace
import csv
import hashlib
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from d15 import sim
from d15.trace import canonical, generate

MAX_SERVICE = 1354  # known generator support at 128 bits and 65%, after reservation
MARGIN = 10  # assumed upper bound on delayed leakage error in microjoules
DECIDE = sim.admit


def guarded(policy, state, x, cost):
    original = DECIDE(policy, state, x, cost)
    if not original.grant:
        return original
    assert cost == 8 and x.cap_uJ == 15000
    fixed = x.base_uJ - 5*min(x.D, x.B-x.H)
    limit = max(0, (x.cap_uJ-fixed-MARGIN-5*MAX_SERVICE)//(cost-5))
    return replace(original, grant=min(original.grant, limit))


def main():
    rows = []
    for name in ('mixed','render','noisy','constant','alternating','pressure','collapse','hot'):
        tr = generate({'scenario':name}, 42)
        digest = hashlib.sha256(canonical(tr)).hexdigest()
        for arm in ('fixed','floor','d15'):
            for enabled in (False,True):
                with patch.object(sim, 'admit', guarded if enabled else DECIDE):
                    data = sim.run(tr, arm)
                assert sim.admit is DECIDE
                m, events = data['metrics'], data['events']
                assert all(e['A'] <= MAX_SERVICE and
                           e['leak_uJ']-e['predicted_leak_uJ'] <= MARGIN for e in events)
                assert all(e['fg_served']+e['ai_served'] <= e['A'] for e in events)
                assert sum(e['energy_uJ'] for e in events) == m['energy_uJ']
                assert sum(e['ai_served'] for e in events[:1000]) == m['ai_window']
                rows.append(dict(scenario=name, seed=42, policy=arm, guard=int(enabled),
                            AI_credits=m['ai_window'], FG_misses=m['fg_misses'],
                            FG_jobs=m['fg_jobs'], p99_ms=m['p99_ms'],
                            drain_ms=m['drain_ms'], energy_uJ=m['energy_uJ'],
                            over_epochs=m['over_epochs'], peak_uJ=max(e['energy_uJ'] for e in events),
                            unfinished=m['ai_left']+m['fg_left'], stalls=m['stalls'], sha256=digest))
    path = ROOT/'results'/'checks'/'headroom.csv'
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    print(len(rows), 'exploratory runs, guarded epochs over target',
          sum(r['over_epochs'] for r in rows if r['guard']))


if __name__ == '__main__':
    main()
