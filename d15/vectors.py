"""Supplied directed cases, legal initialization and deterministic RTL export."""
import csv
from dataclasses import astuple, fields
from pathlib import Path
from random import Random
from .controller import Inputs, State, reference, fixed

VECTORS = Path(__file__).resolve().parents[1] / 'data' / 'controller-vectors.csv'
COOL = Inputs(1, 0, 750, 1000, 0, 0, 1, 0, 15000, 12000)


def cases(path):
    ins, outs = [[f.name for f in fields(t)] for t in (Inputs, State)]
    with Path(path).open(encoding='utf-8', newline='') as f:
        rows = csv.DictReader(f)
        if rows.fieldnames != ['case','prior_hold','prior_cool', *ins, *outs]:
            raise ValueError('invalid vector columns')
        for row in rows:
            prior = State(hold=int(row['prior_hold']), cool=int(row['prior_cool']),
                          reduce=int(row['prior_hold']))
            x = Inputs(*(int(row[key]) for key in ins))
            expected = State(*(int(row[key]) for key in outs))
            yield row['case'], prior, x, expected


def preamble(prior):
    yield 0, 1, COOL
    for _ in range(prior.cool if prior.hold else 8):
        yield 1, 1, COOL


def verify(path=VECTORS):
    count = 0
    for name, prior, x, expected in cases(path):
        for model in (reference, fixed):
            state = State()
            for rst_n, tick, sample in preamble(prior):
                state = model(state, sample, rst_n=rst_n, tick=tick)
            if state != prior or model(prior, x) != expected or model(state, x) != expected:
                raise ValueError(f'{name} mismatch in {model.__name__}')
        count += 1
    if not count:
        raise ValueError('empty vector set')
    return count


def stream(seed, count):
    for _, prior, x, _ in cases(VECTORS):
        yield from preamble(prior)
        yield 1, 1, x
    for _ in range(128):
        yield 1, 0, COOL
    yield 0, 0, COOL
    rng = Random(seed)
    for i in range(count):
        b = rng.randrange(65536)
        h = rng.randrange(b+1) if i % 97 else 65535
        n = rng.randint(1, 255) if i % 89 else 0
        capacity = n * max(0, b-h)
        d = rng.choice([0, capacity, capacity+1, rng.randrange(capacity+1),
                        2**32-1, max(0, capacity-1)])
        cap = rng.randint(1, 20000) if i % 109 else 0
        x = Inputs(int(i % 149 != 0), 3 if i % 173 == 0 else rng.randrange(3),
                   800 if i % 73 == 0 else rng.randint(-32768, 799),
                   b, h, d, n, rng.randrange(65536), cap, rng.randrange(cap+16))
        yield int(i % 223 != 0), int(i % 17 != 0), x


def export(path, seed, count):
    verify()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    state = State()
    with path.open('w', encoding='ascii', newline='\n') as f:
        for i, (rst_n, tick, x) in enumerate(stream(seed, count), 1):
            state = reference(state, x, tick=tick, rst_n=rst_n)
            print(rst_n, tick, *astuple(x), *astuple(state), file=f)
    return i
