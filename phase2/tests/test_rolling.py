"""Independent directed checks for the online rolling allocator, no policy replay."""
from copy import deepcopy
from itertools import groupby
from random import Random
import unittest

from phase2.extension.rolling import Allocator


def arrival(name, t, count):
    return dict(id=name, release3=t, credits=count, kind='ai', deadline3=None)


class Rolling(unittest.TestCase):
    def test_split_42_43_43(self):
        alloc = Allocator()
        # Release order inside a simultaneous batch must not change the FIFO tie.
        self.assertEqual(alloc.step(0,[arrival('b',0,64),arrival('a',0,20000)],0), [])
        for t in range(1,294):
            self.assertEqual(alloc.step(t,[],0), [])
        self.assertEqual(alloc.step(294,[],42), [['a',42]])
        self.assertEqual(alloc.step(295,[],43), [['a',22],['b',21]])
        self.assertEqual(alloc.step(296,[],43), [['b',43]])
        self.assertEqual(alloc.step(297,[],1), [['a',1]])

    def test_partial_retirement_then_oldest_next_job(self):
        a = Allocator()
        a.step(0,[arrival('a',0,1024),arrival('b',0,64)],0)
        self.assertEqual(a.step(1,[],64), [['a',64]])
        a.step(3,[arrival('c',3,64)],0)
        self.assertEqual(a.step(96,[],64), [['b',64]])
        self.assertEqual(a.step(97,[],10), [['a',10]])
        # A has 54 credits dating from time 2 and 10 from time 98.
        # C has 64 from time 3, exactly eligible. Only 54 from A rank ahead of C.
        self.assertEqual(a.step(99,[],140), [['a',54],['c',64],['a',22]])

    def test_threshold_and_clock_origin(self):
        a = Allocator()
        a.step(0,[arrival('a',0,1000),arrival('b',0,8)],64)
        self.assertEqual(a.step(95,[],1), [['a',1]])
        self.assertEqual(a.step(96,[],1), [['b',1]])
        self.assertEqual(a.step(97,[],8), [['b',7],['a',1]])
        # At t=97, completed service at t=1 has just reached age 96.
        # An arrival at the same timestamp ties it, so older release wins.
        b = Allocator()
        b.step(0,[arrival('z',0,500)],64)
        b.step(1,[arrival('a',1,7)],0)
        self.assertEqual(b.step(97,[],72), [['z',64],['a',7],['z',1]])

    def test_atomic_invalid_calls_and_demand_limits(self):
        a = Allocator()
        j = arrival('j',0,1)
        for t, jobs, count in ((-1,[],0),(False,[],0),(0,[],True),(0,[],0.5),
                               (0,[j,j],0),(0,[j],2),(0,[j],-1),
                               (0,[dict(j,release3=1)],0),(0,[dict(j,kind='fg')],0),
                               (0,[dict(j,credits=0)],0),(0,[dict(j,deadline3=9)],0)):
            with self.assertRaises(ValueError):
                a.step(t,jobs,count)
        self.assertEqual(a.step(0,[j],1), [['j',1]])
        for t, jobs, count in ((0,[],0),(1,[arrival('j',1,1)],1),(1,[],1)):
            with self.assertRaises(ValueError):
                a.step(t,jobs,count)
        self.assertEqual(a.step(1,[arrival('k',1,2**32-1)],65535), [['k',65535]])
        self.assertEqual(a.step(1000,[],0), [])
        self.assertEqual(a.step(1001,[],2**32-1-65535), [['k',2**32-1-65535]])
        with self.assertRaises(ValueError):
            a.step(1002,[],1)

    def test_history_oracle_and_issue_conservation(self):
        # Independent reference retains each transfer time, builds a fresh list
        # of eligible individual credits, then assigns the balance in FIFO order.
        rng = Random(42)
        alloc = Allocator()
        released, left, history = {}, {}, {}
        for t in range(601):
            arrivals = []
            if t < 450 and t % 45 == 0:
                for suffix in ('x','b'):
                    name = f'{t}{suffix}'
                    left[name] = rng.randint(1,230)
                    released[name] = t
                    history[name] = []
                    arrivals.append(arrival(name,t,left[name]))
            amount = min(sum(left.values()),rng.choice([0,0,0,0,1,3,9]))
            if t == 600:
                amount = sum(left.values())
            ready = sorted((released[n],n) for n in left if left[n])
            obligations = []
            for release,n in ready:
                times = ([release]*64 + history[n])[-64:]
                obligations.extend((ts,release,n) for ts in times if ts+96 <= t)
            sequence = []
            for _,_,n in sorted(obligations):
                if len(sequence)==amount:
                    break
                if left[n]:
                    sequence.append(n)
                    left[n] -= 1
            for _,n in ready:
                paid = min(left[n],amount-len(sequence))
                sequence.extend([n]*paid)
                left[n] -= paid
            for n in sequence:
                history[n].append(t+1)
            expected = [[n,len(list(g))] for n,g in groupby(sequence)]
            saved = deepcopy(arrivals)
            got = alloc.step(t,arrivals,amount)
            self.assertEqual(got,expected,f'seed 42, t3={t}')
            self.assertEqual(sum(c for _,c in got),amount)
            self.assertEqual(arrivals,saved)
        self.assertEqual(sum(left.values()),0)
