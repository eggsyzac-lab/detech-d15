"""Check actual work, rail balance, frame aggregation and absence of lookahead."""
from collections import Counter
from copy import deepcopy
import unittest

from d15.trace import generate
from phase2 import workloads
from phase2.analysis import score
from phase2.engine import POLICIES, run


def case(jobs, cap=15, available=1290):
    t = generate(dict(scenario='constant',window_ms=1,drain_ms=0,cap_W=cap),42)
    t['jobs'] = jobs
    t['supply'][0]['A'] = available
    return t


def fg(name, credits, start):
    return dict(kind='fg',id=name,credits=credits,release3=start,deadline3=3)


class Replay(unittest.TestCase):
    def test_impossible_load_and_equality(self):
        t = case([fg('j',1901,0)],available=1901)
        e = run(t,'d15_02')['events'][0]
        self.assertEqual((e['energy_uJ'],e['fg_served'],e['over_actual']), (15000,1900,0))
        t = case([fg('f',1,0),dict(kind='ai',id='a',credits=500,release3=0,deadline3=None)],cap=1)
        for p in POLICIES:
            r = run(t,p)
            e = r['events'][0]
            self.assertEqual((e['energy_uJ'],e['impossible_base'],e['over_actual']), (4000,1,1))
            self.assertEqual(e['grant']+e['fg_served']+e['ai_served'],0)
            self.assertEqual(r['metrics']['excess_uJ'],3000)

    def test_grouped_deadlines(self):
        for amount,miss,tail in ((1,0,3),(431,1,None)):
            t = case([fg('early',1,0),fg('late',amount,2)])
            r = run(t,'d15_02')
            m = score(t,r)
            self.assertEqual((m['fg_frames'],m['fg_misses'],m['p99_3']), (1,miss,tail))
            self.assertEqual(r['slices'][1]['fg_served'],0)
        t = case([fg('a',1,0),fg('b',1,2)],available=0)
        self.assertEqual(score(t,run(t,'d15_02'))['fg_misses'],1)

    def test_work_horizon_and_idle_extension(self):
        t = generate(dict(scenario='constant',window_ms=1,drain_ms=5),42)
        t['jobs'] = [dict(kind='fg',id='x',credits=1291,release3=0,deadline3=3)]
        result = run(t,'d15_02')
        m = score(t,result)
        self.assertEqual((m['drain_ms'],m['fg_misses'],m['p99_3']), (1,1,4))
        self.assertEqual(m['common_uJ'],m['energy_uJ']+4*5500)
        ext = run(t,'d15_02',horizon_ms=6)
        self.assertEqual(ext['metrics']['work_ms'],2)
        self.assertEqual(ext['metrics']['work_uJ'],m['energy_uJ'])
        self.assertEqual(len(ext['events']),6)
        self.assertTrue(all(e['fg_served']==0 for e in ext['events'][2:]))
        with self.assertRaises(ValueError):
            run(t,'d15_02',horizon_ms=7)

    def test_causal_suffix(self):
        original = workloads.generate('staged',42)
        altered = deepcopy(original)
        for j in altered['jobs']:
            if j['release3'] >= 473:
                j['credits'] += 9200
        for e in altered['supply'][158:]:
            e['A'] = 0
        # The new stage arrives at the third slice of epoch 157.
        self.assertIn(473,[j['release3'] for j in altered['jobs']])
        for p in ('d15_02','reclaim','priority'):
            a,b = run(original,p), run(altered,p)
            self.assertEqual(a['slices'][:473],b['slices'][:473])
            self.assertEqual(a['events'][:157],b['events'][:157])
            self.assertNotEqual(a['slices'][473]['ready_fg'],b['slices'][473]['ready_fg'])

    def test_staged_seed42_balances(self):
        t = workloads.generate('staged',42)
        for policy in POLICIES:
            r = run(t,policy)
            self.assertEqual(score(t,r)['fg_frames'],60)
            served = Counter()
            jobs = {j['id']:j for j in r['jobs']}
            for i,e in enumerate(r['events']):
                used = 3500 + e['aux_uJ'] + e['leak_uJ']
                for s in r['slices'][3*i:3*i+3]:
                    self.assertEqual(s['energy_before_uJ'],used)
                    self.assertEqual(s['room_uJ'],15000-used)
                    self.assertLessEqual(s['ai_served']+s['fg_served'],s['available'])
                    for name,cost in [('fg',5),('ai',8)]:
                        allocations = s[name+'_alloc']
                        self.assertEqual(sum(v for _,v in allocations),s[name+'_served'])
                        for key,amount in allocations:
                            self.assertGreater(amount,0)
                            self.assertLessEqual(jobs[key]['release3'],s['t3'])
                            self.assertEqual(jobs[key]['kind'],name)
                            served[key] += amount
                            used += amount*cost
                    self.assertEqual(s['energy_after_uJ'],used)
                    self.assertLessEqual(used,15000)
                    if s['blocked']:
                        self.assertEqual(s['ai_served'],0)
                self.assertEqual(used,e['energy_uJ'])
            for key,j in jobs.items():
                self.assertEqual(served[key]+j['left'],j['credits'])
