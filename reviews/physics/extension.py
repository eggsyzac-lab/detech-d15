"""Read-only, independent arithmetic and development replay audit."""
import csv
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from d15 import sim
from d15.trace import generate, canonical

DECIDE = sim.admit


def read(name, count):
    with (ROOT / 'results' / (name + '.csv')).open(encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == count
    return rows


def architecture():
    for row in read('architecture/cache', 18):
        size, ai, bypass, f, a, total = map(int, row.values())
        # One group per MiB, valid only for these aligned sequential scans.
        cache = []
        traffic = [0, 0]
        for _ in range(3):
            for i in range(ai+6):
                if i not in cache:
                    traffic[int(i >= 6)] += 1
                else:
                    cache.remove(i)
                if not bypass or i < 6:
                    cache.insert(0, i)
                    cache = cache[:size]
        assert [f, a, total] == traffic + [sum(traffic)]
    for row in read('architecture/roofline', 18):
        g, b, i, peak, ceiling = map(int, row.values())
        assert peak == 128*g and abs(1/max(1/peak, 1/(i*b))-ceiling) < 1e-9
    for row in read('architecture/tiles', 4):
        edge, n, tiles, used, free = map(int, row.values())
        assert tiles == len(range(0, 1920, edge))*len(range(0, 1080, edge))
        assert used == 16*edge*edge*n and free+used == 65536


def bounded(policy, state, x, cost):
    y = DECIDE(policy, state, x, cost)
    base = x.base_uJ-5*min(x.D, x.B-x.H)
    assert cost == 8 and base+6780 <= x.cap_uJ == 15000
    g = y.grant
    while base+10+5*(1354-g)+8*g > 15000:
        g -= 1
    return replace(y, grant=g)


def replay():
    per = [[], []]
    for row in read('checks/headroom', 48):
        tr = generate({'scenario': row['scenario']}, 42)
        assert row['seed'] == '42' and sha256(canonical(tr)).hexdigest() == row['sha256']
        flag = int(row['guard'])
        with patch.object(sim, 'admit', bounded if flag else DECIDE):
            output = sim.run(tr, row['policy'])
        ev, jobs = output['events'], output['jobs']
        f = [j for j in jobs if j['kind'] == 'fg']
        assert 0 < len(f) < 100  # nearest rank p99 equals maximum for these samples
        energy = [3500+r['aux_uJ']+r['leak_uJ']+5*r['fg_served']+8*r['ai_served'] for r in ev]
        assert all(e == r['energy_uJ'] for r, e in zip(ev, energy))
        check = [sum(r['ai_served'] for r in ev[:1000]),
                 sum(j['done3'] > j['deadline3'] for j in f), len(f),
                 max(j['done3']-j['release3'] for j in f)/3, len(ev)-1000,
                 sum(energy), sum(e > 15000 for e in energy), max(energy),
                 sum(j['left'] for j in jobs), sum(r['denied'] == 100 for r in ev)]
        assert check == list(map(float, list(row.values())[4:-1]))
        per[flag].extend((r['A'], r['leak_uJ']-r['predicted_leak_uJ'], e,
                          r['predicted_leak_uJ']+3500+r['aux_uJ']) for r, e in zip(ev, energy))
    print('guard epochs max_A max_leak_underestimate_uJ peak_uJ max_fixed_uJ over_epochs')
    for i, p in enumerate(per):
        print(i, len(p), *(max(c) for c in zip(*p)), sum(e > 15000 for a, l, e, u in p))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without optimization to enable checks')
    architecture()
    replay()
