"""Run from the repository root using python -m d15."""
import argparse
import json
from pathlib import Path

from .vectors import VECTORS, verify, export


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('verify').add_argument('--vectors', type=Path, default=VECTORS)
    for name in ('simulate', 'sweep', 'export', 'dev'):
        p = commands.add_parser(name)
        p.add_argument('--seed', type=int, default=42)
        p.add_argument('--out', type=Path, required=True)
        if name == 'simulate':
            p.add_argument('--config', type=Path, required=True)
        if name == 'export':
            p.add_argument('--count', type=int, default=10000)
    args = parser.parse_args()
    try:
        if args.command == 'verify':
            print(f'PASS {verify(args.vectors)} vectors, direct and reachable, both models')
        elif args.command == 'export':
            if args.count < 0:
                raise ValueError('count must be nonnegative')
            print(f'Exported {export(args.out, args.seed, args.count)} edges')
        else:
            from .report import campaign
            cfg = None
            if args.command == 'simulate':
                cfg = json.loads(args.config.read_text(encoding='utf-8'))
            campaign(args.command, cfg, args.seed, args.out)
    except (OSError, ValueError) as e:
        parser.error(str(e))


if __name__ == '__main__':
    main()
