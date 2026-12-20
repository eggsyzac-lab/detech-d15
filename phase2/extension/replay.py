"""Compose the fixed D15-02 issue stream and the rolling job allocator."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import csv

from d15.trace import canonical
from phase2 import engine, workloads
from phase2.analysis import score
from .study import allocations, measure


def run(trace):
    """Replay assignments only. Rebuild all job-dependent fields and alerts."""
    raw = engine.run(trace, 'd15_02')
    jobs = {j['id']: j for j in raw['jobs'] if j['kind'] == 'ai'}
    arrivals = defaultdict(list)
    for key, j in jobs.items():
        arrivals[j['release3']].append(key)
        j.update(left=j['credits'], first3=None, done3=None, window_served=0,
                 max_gap3=0, max_weak3=0, job_stalls=0, weak_stalls=0,
                 min_100ms=None, underserved_windows=0)
    active = {}
    for t, parts in enumerate(allocations(trace, raw)):
        s = raw['slices'][t]
        e = raw['events'][t//3]
        if not t % 3:
            e.update(job_stalls=0, weak_stalls=0)
        for key in sorted(arrivals[t]):
            active[key] = engine._Monitor()
        totals = defaultdict(int)
        for key, n in parts:
            totals[key] += n
        if sum(jobs[k]['left'] for k in active) != s['ready_ai'] or not totals.keys() <= active.keys():
            raise ValueError('inconsistent active queue')
        zero, weak = [], []
        for key in list(active):
            j, n = jobs[key], totals[key]
            if n:
                if not 0 < n <= j['left']:
                    raise ValueError('job overserved')
                j['first3'] = j['first3'] or t+1
                j['left'] -= n
                j['window_served'] += n*e['window']
                if not j['left']:
                    j['done3'] = t+1
            active[key].sample(j, n, zero, weak)
            if not j['left']:
                del active[key]
        s.update(ai_alloc=parts, job_alerts=zero, weak_alerts=weak)
        e['job_stalls'] += len(zero)
        e['weak_stalls'] += len(weak)
    m = raw['metrics']
    for key in ('job_stalls', 'weak_stalls', 'underserved_windows'):
        m[key] = sum(j[key] for j in jobs.values())
    for key in ('max_gap3', 'max_weak3'):
        m[key] = max((j[key] for j in jobs.values()), default=0)
    m['ai_done_window'] = sum(j['window_served'] == j['credits'] for j in jobs.values())
    return raw


def check():
    root = Path(__file__).resolve().parents[2]
    checked = 0
    with (root / 'results/phase2/rolling.csv').open(encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row['policy'] != 'rolling':
                continue
            tr = workloads.generate(row['scenario'], int(row['seed']))
            raw = run(tr)
            log = [s['ai_alloc'] for s in raw['slices']]
            if sha256(canonical(log)).hexdigest() != row['alloc_hash']:
                raise ValueError('allocation digest mismatch')
            for data in (measure(tr, log), score(tr, raw), raw['metrics']):
                for k in data.keys() & row.keys():
                    # The engine's fragment miss count is superseded by frame scoring.
                    if data is raw['metrics'] and k == 'fg_misses':
                        continue
                    if str(data[k] if data[k] is not None else '') != row[k]:
                        raise ValueError((row['seed'], k, data[k], row[k]))
            checked += 1
    if checked != 32:
        raise ValueError('run set incomplete')
    print('Rolling replay matches all 32 allocation logs and scores')


if __name__ == '__main__':
    check()
