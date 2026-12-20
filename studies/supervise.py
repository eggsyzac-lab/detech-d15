"""Online FIFO starvation monitor and post-run replay for integral AI releases.

Inputs are the jobs arriving NOW and actual AI credits served this millisecond.
Reporting never changes the production decisions or grants.
"""
from collections import deque
import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Monitor:
    def __init__(self):
        self.queue = deque()
        self.ms = 0
        self.max_wait = self.episodes = 0
        self.seen = set()

    def tick(self, arrivals, served):
        """Accept (job ID, credits) for this boundary. Return new alerts at epoch end."""
        if type(served) is not int or served < 0:
            raise ValueError('invalid service')
        for name, amount in sorted(arrivals):
            if name in self.seen or type(amount) is not int or amount <= 0:
                raise ValueError('invalid arrival')
            self.seen.add(name)
            self.queue.append([name, amount, 0])
        alerts = []
        for job in self.queue:
            take = min(job[1], served)
            served -= take
            job[1] -= take
            job[2] = 0 if take else job[2]+1
            self.max_wait = max(self.max_wait, job[2])
            if job[2] == 100:
                self.episodes += 1
                alerts.append(dict(job=job[0], start_ms=self.ms-99,
                                   alert_at_ms=self.ms+1, remaining=job[1]))
        while self.queue and self.queue[0][1] == 0:
            self.queue.popleft()
        if served:
            raise ValueError('service beyond ready work')
        self.ms += 1
        return alerts


def check(trial, label, totals, alerts):
    jobs, events = trial['jobs'], trial['events']
    ai = [j for j in jobs if j['kind']=='ai']
    agenda = {}
    for j in ai:
        if j['release3']%3:
            raise ValueError('monitor requires integer ms AI arrivals')
        agenda.setdefault(j['release3']//3, []).append((j['id'], j['credits']))
    watch = Monitor()
    affected = set()
    for t,e in enumerate(events):
        if e['ms'] != t:
            raise ValueError('missing or unordered event')
        for item in watch.tick(agenda.get(t, []), e['ai_served']):
            affected.add(item['job'])
            alerts.append({**label, **item})
    left = {name: amount for name,amount,_ in watch.queue}
    if left != {j['id']:j['left'] for j in ai if j['left']} or len(watch.seen)!=len(ai):
        raise ValueError('per-job residual mismatch')
    totals.append({**label, 'jobs':len(ai), 'jobs_stalled':len(affected),
                   'job_streaks':watch.episodes, 'max_denied_ms':watch.max_wait,
                   'queue_streaks':sum(e['stall'] for e in events), 'unfinished_jobs':len(left)})


def save(dest, totals, alerts):
    dest.mkdir(parents=True, exist_ok=True)
    for name,rows in [('summary',totals),('alerts',alerts)]:
        with (dest/(name+'.csv')).open('w',encoding='utf-8',newline='') as f:
            fields = list(rows[0]) if rows else ['case','seed','policy','job','start_ms','alert_at_ms','remaining']
            w = csv.DictWriter(f, fields, lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    print(dest.name, len(totals), 'runs,', len(alerts), 'job stall episodes')


def heldout(fetch, dest):
    totals, alerts = [], []
    with (ROOT/'results/validation/hashes.csv').open(encoding='utf-8') as f:
        for h in csv.DictReader(f):
            payload = fetch(h['log'])
            if sha256(payload).hexdigest() != h['clean_a'] or h['clean_b'] != h['clean_a']:
                raise ValueError('unverified raw log')
            case, seed, policy = Path(h['log']).stem.split('-')
            check(json.loads(payload), dict(case=case,seed=seed,policy=policy), totals, alerts)
    save(dest/'heldout', totals, alerts)


def bundle(folder, dest):
    summary = json.loads((folder/'summary.json').read_bytes())
    if summary['mode'] != 'simulate':
        raise ValueError('expected a single-trace simulation directory')
    totals, alerts = [], []
    for m in summary['metrics']:
        trial = {}
        for key,columns in [('jobs',('release3','credits','left')),('events',('ms','ai_served','stall'))]:
            with (folder/(key+'.csv')).open(encoding='utf-8',newline='') as f:
                trial[key] = [dict(row, **{k:int(row[k]) for k in columns})
                              for row in csv.DictReader(f) if row['policy']==m['policy']]
        check(trial, dict(case=m['case'],seed=summary['seed'],policy=m['policy']), totals, alerts)
    save(dest/'bundle',totals,alerts)


def development(dest):
    from d15.report import workloads
    from d15.sim import run, POLICIES
    for mode in ('dev','sweep'):
        totals, alerts = [], []
        saved = json.loads((ROOT/'results'/mode/'summary.json').read_bytes())
        expected = {(r['case'],r['policy']):r for r in saved['metrics']}
        for case,tr in workloads(mode,{},42):
            for p in POLICIES:
                trial = run(tr,p)
                if expected.pop((case,p)) != dict(case=case,policy=p,**trial['metrics']):
                    raise ValueError('original run mismatch')
                check(trial, dict(case=case,seed=42,policy=p), totals, alerts)
        if expected:
            raise ValueError('missing cases')
        save(dest/mode, totals, alerts)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    source = ap.add_mutually_exclusive_group()
    source.add_argument('--raw',type=Path, help='Validation JSON directory or companion ZIP')
    source.add_argument('--bundle',type=Path, help='Directory produced by d15 simulate')
    ap.add_argument('--out',type=Path, default=ROOT/'results/monitor')
    args = ap.parse_args()
    if args.bundle:
        bundle(args.bundle,args.out)
    elif args.raw and args.raw.is_dir():
        heldout(lambda n:(args.raw/n).read_bytes(),args.out)
    elif args.raw:
        with ZipFile(args.raw) as z:
            heldout(z.read,args.out)
    else:
        development(args.out)
