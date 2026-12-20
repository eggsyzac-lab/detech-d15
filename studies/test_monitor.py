"""Run python -B -m unittest studies.test_monitor -v from the root."""
import unittest
from studies.supervise import Monitor


class MonitorTests(unittest.TestCase):
    def test_wait_behind_busy_job(self):
        m = Monitor()
        for t in range(99):
            self.assertEqual(m.tick([('a',100),('b',4)] if t==0 else [],1),[])
        self.assertEqual(m.tick([],1),[dict(job='b',start_ms=0,alert_at_ms=100,remaining=4)])
        self.assertEqual(m.tick([],1),[])
        self.assertEqual(m.episodes,1)

    def test_interrupted_denial_and_sticky_episode(self):
        m = Monitor()
        m.tick([('a',2)],0)
        for _ in range(98):
            m.tick([],0)
        self.assertEqual(m.tick([],1),[])
        for _ in range(200):
            m.tick([],0)
        self.assertEqual((m.max_wait,m.episodes),(200,1))
        m.tick([],1)
        self.assertFalse(m.queue)

    def test_fifo_ties_split_and_bad_service(self):
        m = Monitor()
        m.tick([('c',3),('b',4),('a',2)],5)
        self.assertEqual(list(m.queue),[['b',1,0],['c',3,1]])
        with self.assertRaises(ValueError):
            m.tick([],5)
