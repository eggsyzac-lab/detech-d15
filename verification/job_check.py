"""Independent retrospective scan of saved raw logs. No simulator imports or runs."""
from bisect import bisect_left, bisect_right
import csv
from itertools import accumulate
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ('fixed', 'greedy', 'floor', 'd15')


def audit(events, jobs):
    """Intersect each FIFO job's range of credit ordinals with per-epoch transfers."""
    served = [int(e['ai_served']) for e in events]
    if any(int(e['ms']) != k or served[k] < 0 for k,e in enumerate(events)):
        raise ValueError('bad service series')
    ends = list(accumulate(served))
    ai = sorted((j for j in jobs if j['kind']=='ai'), key=lambda j:(int(j['release3']), j['id']))
    low = 0
    maximum = alerts = 0
    for job in ai:
        arrival, remainder = divmod(int(job['release3']), 3)
        if remainder or int(job['left']):
            raise ValueError('audit expects whole-ms releases and completed jobs')
        high = low + int(job['credits'])
        first = bisect_right(ends,low)
        last = bisect_left(ends,high)
        if first < arrival or last >= len(ends) or last != (int(job['done3']) - 1)//3:
            raise ValueError('service attribution disagrees with release or completion')
        # All full zero-service runs are gaps between touches including release.
        touches = [arrival - 1] + [k for k in range(first,last+1) if served[k]]
        gaps = [b-a-1 for a,b in zip(touches,touches[1:])]
        alerts += sum(g >= 100 for g in gaps)
        maximum = max(maximum, *gaps)
        low = high
        if job['id'] == 'a00003':
            example = (arrival, first, last, max(gaps))
    if low != ends[-1] or not ai:
        raise ValueError('wrong workload size')
    return alerts, maximum, sum(int(e['stall']) for e in events), example


def main(raw):
    def read(name):
        with (ROOT/'results/mixed'/name).open(encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))
    es, js = read('events.csv'), read('jobs.csv')
    print('dev42 policy alerts max_ms queue_alerts a00003(release,first,last,max_gap)')
    for p in POLICIES:
        print(p, *audit([e for e in es if e['policy']==p], [j for j in js if j['policy']==p]))
    print('heldout scenario policy alerts max_ms queue_alerts per_seed_alerts')
    seeds = json.loads((ROOT/'validation/seeds.json').read_bytes())
    for scenario, ids in seeds.items():
        for p in POLICIES:
            rows = []
            for seed in ids:
                data = json.loads((raw/f'{scenario}-{seed}-{p}.json').read_bytes())
                rows.append(audit(data['events'], data['jobs']))
            counts, maxima, queue, _ = zip(*rows)
            print(scenario,p,sum(counts),max(maxima),sum(queue),counts)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
