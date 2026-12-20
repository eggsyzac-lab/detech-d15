"""Prospective arithmetic cases for the issue-time energy check."""
import itertools
import unittest

from phase2.engine import spend


class Ledger(unittest.TestCase):
    def test_exhaustive_feasible_pairs(self):
        count = 0
        for supply, energy, fg, ai, cost in itertools.product(
                range(7), range(33), range(5), range(5), (4,8,16)):
            # Independently maximize the ordered (foreground, AI) pair.
            f, a = max((u, v) for u in range(fg+1) for v in range(ai+1)
                       if u+v <= supply and 5*u+cost*v <= energy)
            self.assertEqual(spend(supply,energy,fg,ai,cost_uJ=cost),
                             (f,a,energy-5*f-cost*a))
            count += 1
        self.assertEqual(count, 17325)

    def test_rounding_and_priority(self):
        self.assertEqual(spend(2,13,1,1), (1,1,0))
        self.assertEqual(spend(2,12,1,1), (1,0,7))
        self.assertEqual(spend(2,14,1,1), (1,1,1))
        self.assertEqual(spend(2,8,1,2), (1,0,3))
        self.assertEqual(spend(2,4,1,2,cost_uJ=4), (0,1,0))
        self.assertEqual(spend(4096,20000,2**32-1,65535), (4000,0,0))
        self.assertEqual(spend(65535,65535,0,65535), (0,8191,7))
        self.assertEqual(spend(0,65535,65535,65535), (0,0,65535))

    def test_reject_malformed_amounts(self):
        for field in ('available','room_uJ','fg_request','ai_request','cost_uJ'):
            for bad in (-1, 1.5, None, 0 if field=='cost_uJ' else '0'):
                case = dict(available=1,room_uJ=8,fg_request=0,ai_request=1,cost_uJ=8)
                case[field] = bad
                with self.assertRaises(ValueError):
                    spend(**case)
