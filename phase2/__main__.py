"""Local CLI for a paired example or a full dispatch log."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys

from d15 import sim, trace
from . import workloads, engine
from .analysis import score
from .extension import replay

ROOT = Path(__file__).resolve().parents[1]
POLICIES = ('legacy', *engine.POLICIES, 'rolling')


def verify():
    for name in ('candidate', 'protocol', 'extension/freeze'):
        lines = (ROOT / f'phase2/{name}.sha256').read_text(encoding='utf-8').splitlines()
        for line in lines:
            expected, rel = line.split('  ')
            actual = sha256((ROOT / rel).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            if actual != expected:
                raise ValueError(f'{name} mismatch for {rel}')
        print(f'Checked {len(lines)} {name} files', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', default='render',
                        choices=trace.STOCHASTIC + trace.STRESS + ('staged',))
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--policy', choices=(*POLICIES, 'all'), default='d15_02')
    parser.add_argument('--out', type=Path, help='write input and complete raw JSON to a directory')
    parser.add_argument('--check', action='store_true', help='check frozen inputs and exit')
    args = parser.parse_args()
    if args.check:
        verify()
        return
    tr = workloads.generate(args.scenario, args.seed)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / 'trace.json').write_bytes(trace.canonical(tr))
    writer = None
    for name in POLICIES if args.policy == 'all' else (args.policy,):
        if name == 'legacy':
            raw = sim.run(tr, 'd15')
        elif name == 'rolling':
            raw = replay.run(tr)
        else:
            raw = engine.run(tr, name)
        row = dict(scenario=args.scenario, seed=args.seed, policy=name, **score(tr, raw))
        if writer is None:
            writer = csv.DictWriter(sys.stdout, fieldnames=list(row), lineterminator='\n')
            writer.writeheader()
        writer.writerow(row)
        if args.out:
            (args.out / f'{name}.json').write_bytes(trace.canonical(raw))


if __name__ == '__main__':
    main()
