"""Small synthetic traces exercise service, timing, causality and accounting."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import tempfile
from pathlib import Path
import unittest

from d15.controller import Inputs, State
from d15.sim import POLICIES, admit, run
from d15.trace import generate, validate
from d15.vectors import export


def trace(window, drain=0, **extra):
    return generate(dict(scenario='constant', window_ms=window, drain_ms=drain, **extra), 42)


class Service(unittest.TestCase):
    def test_shared_guards_and_policies(self):
        s = State(hold=0, reduce=0)
        x = Inputs(1, 1, 720, 1000, 100, 2600, 3, 1200, 15000, 7000)
        self.assertEqual({p:admit(p,s,x,8).grant for p in POLICIES},
                         dict(fg=0, fixed=225, greedy=900, floor=225, d15=100))
        for p in POLICIES:
            for bad in (dict(age_ms=3),dict(cap_uJ=0),dict(base_uJ=15001),
                        dict(D=2701),dict(temp_dC=800),dict(valid=0)):
                state = admit(p,s,replace(x,**bad),8)
                self.assertEqual((state.reduce,state.grant), (1,0))
            for cost in (4,8,16):
                got = admit(p,s,replace(x,base_uJ=14975),cost)
                self.assertEqual(got.grant, 25//cost if p != 'fg' else 0)

    def test_phase_and_late_service(self):
        t = trace(1000)
        frames = [j for j in t['jobs'] if j['kind'] == 'fg']
        self.assertEqual([j['deadline3'] for j in frames],list(range(50,3001,50)))
        self.assertEqual([j['release3'] for j in frames],list(range(0,3000,50)))
        t = trace(34)
        t['jobs'] = [dict(id='f',kind='fg',release3=100,deadline3=150,credits=2000)]
        events = run(t,'d15')['events']
        last = events[-1]
        self.assertTrue(all(e['fg_served']==0 for e in events[:-1]))
        self.assertEqual((last['F'], last['D'], last['A']), (0,0,1290))
        self.assertEqual(last['fg_served'],860) # 2/3 of a physical epoch
        self.assertEqual(last['partial_fg'],860)
        self.assertFalse(any(e['fault'] for e in events))

    def test_backlog_carry_and_one_miss(self):
        t = trace(4, 6)
        t['jobs'] = [dict(id='a',kind='fg',release3=0,deadline3=3,credits=8500),
                     dict(id='b',kind='fg',release3=0,deadline3=3,credits=1)]
        r = run(t,'d15')
        self.assertEqual([j['done3'] for j in r['jobs']],[20,20])
        self.assertEqual(r['metrics']['fg_misses'],2)
        self.assertEqual(r['metrics']['drain_ms'],3)
        self.assertEqual(r['metrics']['p99_ms'],20/3)
        self.assertTrue(r['metrics']['complete'])
        t = trace(4)
        t['jobs'] = [dict(id='c',kind='fg',release3=0,deadline3=3,credits=1290)]
        self.assertEqual(run(t,'d15')['metrics']['fg_misses'],0) # equal is on time
        t['jobs'][0]['credits'] = 2**32-1
        m = run(t,'d15')['metrics']
        self.assertEqual((m['fg_misses'],m['fg_left'],m['p99_ms']), (1,2**32-1-5160,None))
        self.assertFalse(m['complete'])

    def test_clipped_queue_shortfall_and_fault(self):
        t = trace(10)
        t['jobs'] = [dict(id='a',kind='ai',release3=0,deadline3=None,credits=90000),
                     dict(id='f',kind='fg',release3=21,deadline3=60,credits=1000)]
        t['supply'][7]['A'] = 300
        t['supply'][8]['valid'] = 0
        t['supply'][9]['age_ms'] = 3
        for p in ('fixed','greedy','floor','d15'):
            r = run(t,p)
            e = r['events'][7]
            self.assertEqual((e['Q'],e['ready_ai']), (65535,90000))
            self.assertGreater(e['grant'],0)
            self.assertEqual((e['fg_served'],e['ai_served']), (300,0))
            self.assertEqual(r['metrics']['fault_epochs'],2)
            self.assertEqual(r['metrics']['ai_left'],90000)
            self.assertEqual(r['metrics']['fg_left'],0)
            self.assertTrue(all(e['grant']==0 for e in r['events'][8:]))

    def test_stalls_and_overrun(self):
        t = trace(205, initial_j_C=95, initial_s_C=95, cap_W=8)
        r = run(t,'d15')
        self.assertEqual([e['ms'] for e in r['events'] if e['stall']],[99])
        self.assertEqual(r['metrics']['max_denied'],205)
        self.assertEqual(r['metrics']['stalls'],1)
        self.assertTrue(r['events'][0]['shutdown'])
        self.assertGreater(r['metrics']['over_epochs'],0)
        self.assertGreater(r['events'][0]['energy_uJ'],8000)

    def test_no_lookahead(self):
        t = trace(100)
        other = deepcopy(t)
        for j in other['jobs']:
            if j['release3'] > 150:
                j['credits'] *= 2
        for e in other['supply'][50:]:
            e['A'] = 1
        for p in POLICIES:
            a,b = [run(x,p)['events'] for x in (t,other)]
            self.assertEqual(a[:50],b[:50])
            # Current physical supply may affect service, never this tick's forecast.
            for k in ('B','D','grant','N','base_uJ','S','hold','Q'):
                self.assertEqual(a[50][k],b[50][k])

    def test_conservation(self):
        for scenario in ('late','blocked','mixed','render','noisy','dropout'):
            t = generate(dict(scenario=scenario,window_ms=400,drain_ms=160), 42)
            prior = deepcopy(t)
            for p in POLICIES:
                r = run(t,p)
                m = r['metrics']
                self.assertEqual(t,prior)
                pending = dict(ai=0,fg=0)
                for e in r['events']:
                    for kind in pending:
                        pending[kind] += e[kind+'_requested']-e[kind+'_served']
                        self.assertGreaterEqual(pending[kind],0)
                    self.assertLessEqual(e['ai_served'],e['grant'])
                    self.assertLessEqual(e['grant'],e['Q'])
                    self.assertGreaterEqual(e['wasted'],0)
                    self.assertEqual(e['wasted']+e['fg_served']+e['ai_served'],e['A'])
                    if e['reduce']:
                        self.assertEqual(e['grant'],0)
                    if not e['fault'] and not e['over']:
                        self.assertLessEqual(e['base_uJ']+8*e['grant'], e['cap_uJ'])
                    actual = 3500 + e['leak_uJ'] + e['aux_uJ'] + 5*e['fg_served'] + 8*e['ai_served']
                    self.assertEqual(e['energy_uJ'],actual)
                    self.assertEqual(e['over_actual'],int(actual>e['cap_uJ']))
                for kind, left in pending.items():
                    jobs = [j for j in r['jobs'] if j['kind']==kind]
                    self.assertEqual(sum(j['left'] for j in jobs),left)
                    self.assertEqual(m[kind+'_left'],left)
                    self.assertEqual(m[kind+'_served']+left,sum(j['credits'] for j in jobs))
                    for j in jobs:
                        self.assertEqual(j['done3'] is None, bool(j['left']))
                        if j['done3'] is not None:
                            self.assertGreater(j['done3'],j['release3'])


class InputFormat(unittest.TestCase):
    def test_missing_or_malformed(self):
        for key in ('jobs','config','seed','supply'):
            t = trace(8)
            del t[key]
            with self.assertRaises(ValueError):
                validate(t)
        for key,value in [('A',-1),('A',0.2),('valid',3),('age_ms',256)]:
            t = trace(8)
            t['supply'][0][key] = value
            with self.assertRaises(ValueError):
                validate(t)
        for key,value in [('credits',0),('credits',None),('id',''),('release3',24),
                          ('deadline3',0),('kind','unknown')]:
            t = trace(8)
            t['jobs'][0][key] = value
            with self.assertRaises(ValueError):
                validate(t)
        t = trace(8)
        t['supply'].pop()
        with self.assertRaises(ValueError):
            validate(t)
        t = trace(8)
        t['jobs'].append(t['jobs'][0])
        with self.assertRaises(ValueError):
            validate(t)
        with self.assertRaises(ValueError):
            generate(dict(scenario='constant', bus_bits=96),42)
        with self.assertRaises(ValueError):
            run(trace(8),'oracle')

    def test_export_portable_reproducible(self):
        digests = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as d:
                path = Path(d)/'folder with spaces'/'subdir'/'vectors.txt'
                rows = export(path,42,32)
                payload = path.read_bytes()
                self.assertEqual(rows,len(payload.splitlines()))
                self.assertNotIn(b'\r',payload)
                self.assertTrue(all(len(line.split())==19 for line in payload.splitlines()))
                digests.append(hashlib.sha256(payload).hexdigest())
        self.assertEqual(*digests)
