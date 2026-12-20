"""Replay the original 15 archived inputs. Separate from the new holdout."""
import argparse
import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

from verification.job_check import audit
from .analysis import score
from .engine import run

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / 'results/validation/D15-raw-logs.zip'


def full_ms(raw):
    # Rebuild the original whole-ms gap metric from non-FIFO allocation IDs.
    touches = defaultdict(set)
    served = defaultdict(int)
    for s in raw['slices']:
        for jid, amount in s['ai_alloc']:
            if amount <= 0:
                raise ValueError('nonpositive transfer')
            touches[jid].add(s['ms'])
            served[jid] += amount
    count, longest = 0, 0
    for j in raw['jobs']:
        if j['kind'] != 'ai':
            continue
        if j['release3'] % 3 or j['left'] or served[j['id']] != j['credits']:
            raise ValueError('expected complete jobs at integer release times')
        epochs = [j['release3']//3 - 1, *sorted(touches[j['id']])]
        gaps = [t - p - 1 for p, t in zip(epochs, epochs[1:])]
        count += sum(n >= 100 for n in gaps)
        longest = max(longest, *gaps)
    return count, longest


def rows():
    seeds = json.loads((ROOT / 'validation/seeds.json').read_bytes())
    with ZipFile(ARCHIVE) as z:
        for scenario, ids in seeds.items():
            for seed in ids:
                stem = f'{scenario}-{seed}'
                original = json.loads(z.read(f'{stem}.json'))
                legacy = json.loads(z.read(f'{stem}-d15.json'))
                for policy in ('legacy', 'd15_02'):
                    raw = legacy if policy == 'legacy' else run(original, policy)
                    count, longest = (audit(raw['events'], raw['jobs'])[:2] if policy == 'legacy'
                                      else full_ms(raw))
                    out = score(original, raw)
                    for e in raw['events']:
                        measured = (3500 + e['leak_uJ'] + e['aux_uJ'] +
                                    5 * e['fg_served'] + 8 * e['ai_served'])
                        if measured != e['energy_uJ']:
                            raise ValueError('unreconciled rail ledger')
                    yield dict(scenario=scenario, seed=seed, policy=policy,
                               full_ms_stalls=count, longest_full_ms=longest, **out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, help='write CSV, otherwise verify the published CSV')
    args = ap.parse_args()
    records = list(rows())
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(records[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(records)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_bytes(buf.getvalue().encode())
    elif (ROOT / 'results/phase2/regression.csv').read_bytes() != buf.getvalue().encode():
        raise ValueError('archived regression differs')
    for s in ('mixed', 'render', 'noisy'):
        for p in ('legacy', 'd15_02'):
            group = [r for r in records if r['scenario'] == s and r['policy'] == p]
            print(s, p, {k: sum(r[k] for r in group) for k in (
                'over_epochs', 'full_ms_stalls', 'fg_misses', 'ai_window', 'ai_done_window',
                'energy_uJ', 'common_uJ')}, 'longest ms', max(r['longest_full_ms'] for r in group))


if __name__ == '__main__':
    main()
