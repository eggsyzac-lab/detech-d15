"""Frozen follow-up scorer. Feed only current arrivals and the current AI count."""
from collections import defaultdict
from hashlib import sha256
import argparse
import csv
import io
import json
from pathlib import Path

from d15.trace import canonical
from phase2.engine import run
from phase2.analysis import score
from phase2.workloads import generate
from .rolling import Allocator

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def allocations(tr, raw):
    arrivals = defaultdict(list)
    for j in tr['jobs']:
        if j['kind'] == 'ai':
            arrivals[j['release3']].append(j.copy())
    alloc = Allocator()
    for t, s in enumerate(raw['slices']):
        if t != s['t3']:
            raise ValueError('missing dispatch')
        pieces = alloc.step(t, arrivals[t], s['ai_served'])
        if sum(x for _, x in pieces) != s['ai_served']:
            raise ValueError('budget changed')
        yield pieces


def measure(tr, log):
    jobs = {j['id']: j for j in tr['jobs'] if j['kind'] == 'ai'}
    size = len(log)
    transfers = {k: [0] * size for k in jobs}
    for t, pieces in enumerate(log):
        for key, count in pieces:
            if type(count) is not int or count <= 0 or t < jobs[key]['release3']:
                raise ValueError('invalid allocation')
            transfers[key][t] += count
    waits, latencies, at_end, done_by_end = [], [], [], 0
    droughts = weak = under = max_gap = intervals = 0
    minimum = None
    end = 3 * tr['config']['window_ms']
    for key, j in jobs.items():
        paid = [0]
        gap = elapsed = 0
        series = transfers[key][j['release3']:]
        if sum(series) != j['credits']:
            raise ValueError('expected complete equal work')
        at_end.append(sum(transfers[key][:end]))
        for age, n in enumerate(series, start=1):
            if n and not paid[-1]:
                waits.append(age)
            paid.append(paid[-1] + n)
            if paid[-1] == j['credits']:
                latencies.append(age)
                done_by_end += j['release3'] + age <= end
                break
            gap = 0 if n else gap + 1
            max_gap = max(max_gap, gap)
            droughts += gap == 300
            elapsed = 0 if paid[-1]//64 != paid[-2]//64 else elapsed + 1
            weak += elapsed == 300
            if age >= 300:
                count = paid[-1] - paid[-301]
                intervals += 1
                under += count < 64
                minimum = count if minimum is None else min(count, minimum)
    return dict(ai_window=sum(at_end), ai_done_window=done_by_end, ai_done=len(latencies),
                ai_max_first3=max(waits), ai_p99_3=max(latencies), max_gap3=max_gap,
                job_stalls=droughts, weak_stalls=weak, intervals=intervals,
                min_100ms=minimum, underserved_windows=under, alloc_hash=sha256(canonical(log)).hexdigest())


def rows():
    for group, manifest in [('fresh', HERE / 'inputs.json'),
                            ('regression', HERE.parent / 'validation/traces.json')]:
        for k, digest in json.loads(manifest.read_bytes()).items():
            scenario, seed = k.split('-')
            tr = generate(scenario, int(seed))
            if sha256(canonical(tr)).hexdigest() != digest:
                raise ValueError('input changed')
            raw = run(tr, 'd15_02')
            base = score(tr, raw)
            for p in ('d15_02', 'rolling'):
                log = ([s['ai_alloc'] for s in raw['slices']] if p == 'd15_02'
                       else list(allocations(tr, raw)))
                metrics = measure(tr, log)
                for key in metrics.keys() & base.keys():
                    if (p == 'd15_02' or key in ('ai_done', 'ai_window')) and metrics[key] != base[key]:
                        raise ValueError((k, key, p, metrics[key], base[key]))
                passed = (base['complete'] and not base['over_epochs'] and
                          not metrics['job_stalls'] and not metrics['underserved_windows'])
                yield dict(group=group, scenario=scenario, seed=seed, policy=p,
                           over_epochs=base['over_epochs'], energy_uJ=base['energy_uJ'],
                           fg_misses=base['fg_misses'], **metrics, passed=int(passed))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path)
    args = ap.parse_args()
    records = list(rows())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(buf.getvalue().encode())
    elif (ROOT / 'results/phase2/rolling.csv').read_bytes() != buf.getvalue().encode():
        raise ValueError('published results differ')
    for group in ('fresh', 'regression'):
        for p in ('d15_02', 'rolling'):
            subset = [r for r in records if r['group'] == group and r['policy'] == p]
            print(group, p, len(subset), 'runs', sum(r['passed'] for r in subset), 'passed',
                  sum(r['underserved_windows'] for r in subset), 'deficient windows')
