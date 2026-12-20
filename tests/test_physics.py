"""Independent units, engineering limits and transient solver convergence."""
import csv
from decimal import Decimal
from pathlib import Path
import unittest

from d15.thermal import one, two
from d15.trace import nominal, resolve

ROOT = Path(__file__).resolve().parents[1]


class Physics(unittest.TestCase):
    def test_power_sum_and_screen(self):
        with (ROOT/'data/power-targets.csv').open(encoding='utf-8',newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 6)
        for row in rows:
            total = sum(Decimal(v) for k,v in row.items() if k.endswith('_W') and k!='total_W')
            self.assertEqual(total,Decimal(row['total_W']))
        with (ROOT/'data/thermal-screen.csv').open(encoding='utf-8',newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows),36)
        for row in rows:
            inlet, p, r = [float(row[k]) for k in ('inlet_C','rail_W','R_K_per_W')]
            self.assertEqual(one(20,p,inlet,r,12,1e6),float(row['steady_C']))
            self.assertEqual(int(inlet+p*r <= 75),int(row['within_75C_objective']))
            self.assertAlmostEqual((75-inlet)/p,float(row['R_for_75C_K_per_W']),delta=0.000005)

    def test_credit_and_cache_units(self):
        for bits, pins in ((64,68_264_000_000), (128,136_528_000_000)):
            for pct in (50,65,80):
                cfg = resolve(dict(scenario='constant',bus_bits=bits,efficiency=pct))
                credits = nominal(cfg)
                converted = pins*pct//100//1000
                self.assertTrue(0 <= converted-credits*65536 < 65536)
        kv_bytes = 2*28*2*128*4096*2
        self.assertEqual(kv_bytes,112*1024**2)
        self.assertEqual(kv_bytes+1_120_000_000,1_237_440_512)

    def test_exact_step_and_cooling(self):
        t = one(70,20,35,3,12,10)
        self.assertAlmostEqual(t,76.06337179007583,delta=1e-10)
        a = one(70,20,35,3,12,3)
        self.assertAlmostEqual(one(a,20,35,3,12,7),t,delta=1e-12)
        self.assertAlmostEqual(one(81,0,35,3,12,36),35+46/2.718281828459045,delta=1e-12)
        with self.assertRaises(ValueError):
            one(70,20,35,0,12,1)

    def test_two_node_balance_stability_and_convergence(self):
        # Closed-form modal reference, reviews/physics/modes.csv at one second.
        solution = (61.234263711,55.496418765)
        errors = []
        for steps in (500,1000,2000):
            j,s = 60,55
            for _ in range(steps):
                j2,s2 = two(j,s,14,1,35,.45,2.55,1.5,10.5,1/steps)
                store = (j2-j)*1.5+(s2-s)*10.5
                self.assertAlmostEqual(store, (15-(s-35)/2.55)/steps, delta=1e-12)
                self.assertTrue(35 < j2 < 79.56 and 35 < s2 < 73.26)
                j,s = j2,s2
            errors.append(max(abs(j-solution[0]),abs(s-solution[1])))
        self.assertLess(errors[1],.001)
        self.assertTrue(all(1.9 < a/b < 2.1 for a,b in zip(errors,errors[1:])))
        steady = two(79.55,73.25,14,1,35,.45,2.55,1.5,10.5,.001)
        self.assertEqual(steady,(79.55,73.25))
        for dt in (-1,1,float('nan')):
            with self.assertRaises(ValueError):
                two(60,55,14,1,35,.45,2.55,1.5,10.5,dt)
