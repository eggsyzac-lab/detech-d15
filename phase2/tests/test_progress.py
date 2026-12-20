"""Directed timing and service checks with synthetic, non-held-out jobs."""
import unittest

from d15.trace import generate
from phase2.engine import run


def ai(name, credits, start=0):
    return dict(kind='ai',id=name,credits=credits,release3=start,deadline3=None)


def make(ms, jobs, *, drain=0, available=0, **extra):
    t = generate(dict(scenario='constant',window_ms=ms,drain_ms=drain,**extra),42)
    t['jobs'] = jobs
    for sample in t['supply']:
        sample['A'] = available
    return t


class Progress(unittest.TestCase):
    def test_thresholds_and_drain(self):
        # 303 elapsed thirds, final ages 299, 300, 301. All arrivals in the window.
        t = make(2,[ai('short',5,4),ai('exact',5,3),ai('long',5,2)],drain=99)
        r = run(t,'d15_02')
        for j,age in zip(r['jobs'],(299,300,301)):
            self.assertEqual((j['max_gap3'],j['max_weak3']),(age,age))
            self.assertEqual((j['job_stalls'],j['weak_stalls']),(int(age>=300),)*2)
            self.assertEqual(j['underserved_windows'],max(age-299,0))
            self.assertEqual(j['min_100ms'],0 if age>=300 else None)
            self.assertEqual(j['left'],5)
        for key in ('job_alerts','weak_alerts'):
            self.assertEqual([(s['t3']+1,s[key]) for s in r['slices'] if s[key]],
                             [(302,['long']),(303,['exact'])])
        self.assertEqual(r['metrics']['job_stalls'],2)

    def test_trickle_milestone_and_second_drought(self):
        # Give exactly 63 or 64 credits in epoch 100. No other service for 201 ms.
        for amount in (63,64):
            t = make(201,[ai('j',128)])
            t['supply'][100]['A'] = amount
            r = run(t,'d15_02')
            self.assertEqual(r['jobs'][0]['left'],128-amount)
            self.assertEqual(r['jobs'][0]['first3'],301)
            self.assertEqual([s['t3']+1 for s in r['slices'] if s['job_alerts']], [300,603])
            self.assertEqual([s['t3']+1 for s in r['slices'] if s['weak_alerts']],
                             [300] if amount==63 else [300,603])
            self.assertEqual(r['jobs'][0]['max_weak3'],603 if amount==63 else 302)
            series = [s['ai_served'] for s in r['slices']]
            below = sum(sum(series[i:i+300])<64 for i in range(304))
            self.assertEqual(r['jobs'][0]['underserved_windows'],below)
            self.assertEqual(below,304 if amount==63 else 6)

    def test_completion_on_last_slice_excludes_crossing(self):
        t = make(100,[ai('tiny',1)])
        t['supply'][99]['A'] = 1
        r = run(t,'d15_02')
        j = r['jobs'][0]
        self.assertEqual((j['first3'],j['done3'],j['max_gap3'],j['max_weak3']),
                         (300,300,299,299))
        self.assertEqual((j['job_stalls'],j['weak_stalls'],j['min_100ms']), (0,0,None))

    def test_aggregate_progress_masks_waiting_follower(self):
        t = make(101,[ai('b',1),ai('a',999999)],available=1290)
        r = run(t,'fifo')
        slow = next(j for j in r['jobs'] if j['id']=='b')
        self.assertEqual(r['metrics']['stalls'],0)
        self.assertEqual((slow['first3'],slow['max_gap3'],slow['job_stalls']),(None,303,1))
        self.assertEqual(r['slices'][299]['job_alerts'],['b'])
        self.assertGreater(r['slices'][299]['grant'],0)
        # A later credit must reach the older waiting tranche in rescue mode.
        rescued = run(t,'d15_02')
        b = next(j for j in rescued['jobs'] if j['id']=='b')
        self.assertEqual((b['first3'],b['done3'],b['max_gap3']),(97,97,96))
        self.assertEqual(rescued['metrics']['job_stalls'],0)

    def test_ages_interrupted_recovery_and_delayed_sensor(self):
        t = make(27,[ai('a',99999)],available=1300,sensor_delay_ms=2)
        for index,age in ((0,3),(8,255),(17,2)):
            t['supply'][index]['age_ms'] = age
        t['supply'][18]['valid'] = 0
        r = run(t,'d15_02')
        e = r['events']
        self.assertEqual([q['ms'] for q in e if q['fault']], [0,8,18])
        self.assertEqual([q['ms'] for q in e if q['grant']], [16,17,26])
        self.assertEqual([q['cool'] for q in e[:9]], [0,1,2,3,4,5,6,7,0])
        self.assertEqual(e[16]['cool'],0)
        self.assertTrue(all(q['temp_dC']==round(10*e[k-3]['Tj_C'])
                            for k,q in enumerate(e) if k>=3))
        self.assertFalse(any(s['grant'] and s['blocked'] for s in r['slices']))

    def test_hot_backlog_reports_but_never_overrides(self):
        t = make(101,[ai('a',200),ai('b',99)],available=1200,
                 initial_j_C=85,initial_s_C=84)
        r = run(t,'d15_02')
        self.assertTrue(all(e['hold'] and not e['grant'] for e in r['events']))
        self.assertEqual(r['metrics']['job_stalls'],2)
        self.assertEqual(r['metrics']['ai_left'],299)
