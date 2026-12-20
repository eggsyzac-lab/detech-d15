"""Contract tests. The oracle works in spare capacity rather than reservations."""
import csv
from dataclasses import replace
from pathlib import Path
import random
import unittest

from d15.controller import Inputs, State, fixed, reference

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = Inputs(1, 0, 750, 8, 0, 0, 1, 2, 16, 0)
RESET = State(0, 1, 0, 1, 0, 0, 0)
RUN = State(0, 0, 0, 0, 0, 0, 0)
SEED = 0xD1501
STEPS = 20000
MODELS = (reference, fixed)


def expected(s, i, tick=1, rst_n=1):
    if rst_n == 0:
        return RESET
    if tick == 0:
        return s
    a = i.B - i.H
    if not (i.valid and i.age_ms in (0, 1, 2) and i.N and a >= 0
            and 1 <= i.cap_uJ <= 20000):
        return State(0, 1, 0, 1, 1, 0, 0)
    streak = (s.cool + 1) if s.hold and i.temp_dC <= 750 else 0
    hold = int(i.temp_dC >= 800 or (s.hold and streak < 8))
    spare = a * i.N - i.D
    budget = (i.cap_uJ - i.base_uJ) // 8
    deny = int(hold or min(spare, budget) < 0)
    # Optional service may consume one quarter or all capacity beyond D.
    share = max(a // 4, a - i.D)
    g = 0 if deny else min(i.Q, spare, share, budget)
    return State(g, hold, streak % 8, deny, 0, int(spare < 0), int(budget < 0))


def feasible(a, d, n, q, budget):
    """Try each candidate against the original promises, without a reserve expression."""
    choices = []
    for grant in range(q + 1):
        foreground = a - grant
        if (foreground >= 0 and 8 * grant <= budget and
                (foreground >= d or 4 * foreground >= 3 * a) and
                foreground + (n - 1) * a >= d):
            choices.append(grant)
    return max(choices, default=0)


def stream():
    r = random.Random(SEED)
    for k in range(STEPS):
        if k % 40 < 12:  # Ensure recovery and many legal grants as well as faults.
            yield replace(DEFAULT, temp_dC=r.choice((-32768, 0, 749, 750))), 1, 1
            continue
        b = r.choice((0, 1, 65535, r.randrange(65536)))
        h = r.choice((0, b, r.randrange(b+1), r.randrange(65536)))
        n = r.choice((1, 2, 255, r.randrange(256)))
        limit = max(b-h, 0) * n
        d = r.choice((0, 2**32-1, max(0, limit-1), limit, limit+1, r.randrange(limit+1)))
        cap = r.choice((1, 20000, r.randint(1, 20000), r.randrange(65536)))
        base = r.choice((0, cap, max(0, cap-7), max(0, cap-8), 65535, r.randrange(65536)))
        t = r.choice((-32768, -1, 750, 751, 799, 800, 32767, r.randint(-32768, 32767)))
        i = Inputs(int(r.random() > .06), r.choice((0, 1, 2, 2, 3, 255)), t, b, h, d, n,
                   r.choice((0, 65535, r.randrange(65536))), cap, base)
        yield i, int(r.random() > .12), int(r.random() > .04)


class Controller(unittest.TestCase):
    def check(self, s, i, *, tick=1, rst_n=1, label=''):
        target = expected(s, i, tick, rst_n)
        for model in MODELS:
            got = model(s, i, tick=tick, rst_n=rst_n)
            if got != target:
                self.fail(f'{label} {model.__name__} prior={s} inputs={i} '
                          f'tick={tick} rst_n={rst_n}, expected={target}, got={got}')
        if not rst_n or not tick:
            return target
        self.assertTrue(0 <= target.cool <= 7)
        if target.reduce or target.fault or target.hold or target.infeasible or target.over:
            self.assertEqual(target.grant, 0)
        if not target.fault:
            a = i.B-i.H
            g = target.grant
            self.assertTrue(0 <= g <= min(i.Q, a))
            if i.base_uJ <= i.cap_uJ:
                self.assertLessEqual(i.base_uJ+8*g, i.cap_uJ)
            if i.D <= i.N*a:
                self.assertLessEqual(i.D-min(i.D, a-g), (i.N-1)*a)
            if a-g < i.D and g:
                self.assertGreaterEqual(4*(a-g), 3*a)
        return target

    def test_vectors_direct_and_legal_preambles(self):
        with (ROOT/'data/controller-vectors.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 20)
        for row in rows:
            name = row.pop('case')
            values = {k:int(v) for k,v in row.items()}
            i = Inputs(**{k:values[k] for k in Inputs.__dataclass_fields__})
            answer = State(**{k:values[k] for k in State.__dataclass_fields__})
            hold, cool = values['prior_hold'], values['prior_cool']
            direct = replace(RESET if hold else RUN, cool=cool)
            self.assertEqual(self.check(direct, i, label=name), answer, name)
            s = self.check(RUN, i, rst_n=0, tick=0)
            for _ in range(cool if hold else 8):
                s = self.check(s, DEFAULT)
            self.assertEqual((s.hold, s.cool), (hold, cool))
            self.assertEqual(self.check(s, i, label=name), answer, name)

    def test_enumerate_feasible(self):
        for a in range(9):
            for n in range(1, 5):
                for d in range(n*a+2):
                    for q in (0, 1, 3, 9):
                        for budget in (-1, 0, 7, 8, 17, 72):
                            i = Inputs(1, 2, -32768, a+5, 5, d, n, q, 72, 72-budget)
                            state = self.check(RUN, i)
                            self.assertEqual(state.grant, feasible(a, d, n, q, budget), i)

    def test_boundaries_idle_interruption_and_reset(self):
        s = RESET
        for _ in range(7):
            s = self.check(s, DEFAULT)
        for _ in range(100):
            s = self.check(s, replace(DEFAULT, valid=0, temp_dC=800), tick=0)
        self.assertEqual(s.cool, 7)
        self.assertEqual(self.check(s, replace(DEFAULT, temp_dC=751)), RESET)
        self.assertEqual(self.check(s, replace(DEFAULT, age_ms=3)).cool, 0)
        s = self.check(s, DEFAULT)
        self.assertEqual(s.grant, 2)
        for _ in range(100):
            s = self.check(s, replace(DEFAULT, N=0), tick=0)
            self.assertEqual(s.grant, 2)
        self.assertEqual(self.check(s, replace(DEFAULT, Q=65535), rst_n=0), RESET)
        self.assertEqual(self.check(s, replace(DEFAULT, B=0, D=0)), RUN)
        self.assertEqual(self.check(s, replace(DEFAULT, Q=0)), RUN)
        self.assertEqual(self.check(s, replace(DEFAULT, cap_uJ=0, D=9, base_uJ=17)),
                         State(0, 1, 0, 1, 1, 0, 0))
        self.assertEqual(self.check(s, replace(DEFAULT, temp_dC=800, D=9, base_uJ=17)),
                         State(0, 1, 0, 1, 0, 1, 1))

    def test_reject_malformed(self):
        for field, low, high in (('valid',0,1), ('age_ms',0,255), ('temp_dC',-32768,32767),
                                 ('B',0,65535), ('H',0,65535), ('D',0,2**32-1),
                                 ('N',0,255), ('Q',0,65535), ('cap_uJ',0,65535),
                                 ('base_uJ',0,65535)):
            for bad in (low-1, high+1, 0.5, None, '1'):
                for model in MODELS:
                    with self.assertRaises(ValueError, msg=f'{field}={bad}'):
                        model(RUN, replace(DEFAULT, **{field:bad}))
        for model in MODELS:
            for field in ('tick','rst_n'):
                with self.assertRaises(ValueError):
                    model(RESET, DEFAULT, **{field:2})

    def test_seeded_stream(self):
        s = RESET
        for k, (i, tick, rst_n) in enumerate(stream()):
            s = self.check(s, i, tick=tick, rst_n=rst_n, label=f'seed={SEED} step={k}')
