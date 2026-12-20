"""Generate differential dispatch transactions from replay and direct integer arithmetic."""
from pathlib import Path
from random import Random

from phase2.engine import run
from phase2.workloads import generate


def vectors():
    # All u16 budgets at maximal foreground demand, then all-slot random requests.
    rng = Random(42)
    for room in range(65536):
        yield 8191, room, 8191, 8191
    for _ in range(10000):
        yield rng.randrange(8192), rng.randrange(65536), rng.randrange(8192), rng.randrange(8192)


def transactions():
    for slots, room, f, a in vectors():
        x = min(slots, f, room // 5)
        y = min(slots - x, a, (room - 5 * x) // 8)
        yield slots, room, f, a, x, y, room - 5 * x - 8 * y
    for scenario in ('mixed', 'render', 'noisy', 'staged', 'blocked', 'hot'):
        raw = run(generate(scenario, 42), 'd15_02')
        for s in raw['slices']:
            yield (s['available'], s['room_uJ'], s['fg_request'], s['ai_request'],
                   s['fg_served'], s['ai_served'], 15000 - s['energy_after_uJ'])


if __name__ == '__main__':
    path = Path('build/spend.vec')
    path.parent.mkdir(exist_ok=True)
    rows = list(transactions())
    with path.open('w', encoding='ascii', newline='\n') as out:
        print(len(rows), file=out)
        for row in rows:
            print(*row, file=out)
    print(f'{len(rows)} transactions, including {len(rows)-75536} replay slices')
