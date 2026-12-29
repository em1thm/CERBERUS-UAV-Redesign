import math
import unittest
import return_speed as r


class ReturnTests(unittest.TestCase):
    def test_fixed_covers_every_cell(self):
        nominal, fixed, distance = [r.allowances(k) for k in r.POLICIES]
        self.assertAlmostEqual(max(fixed), max(distance))
        for i, xy in enumerate(r.s.POSITION):
            self.assertAlmostEqual(distance[i], math.hypot(*xy)*r.PROFILE.travel_w/5400)
            self.assertGreaterEqual(fixed[i]+1e-10, distance[i])
            self.assertAlmostEqual(fixed[i]-nominal[i], max(nominal)/3)

    def test_no_slowdown(self):
        for policy in r.POLICIES:
            self.assertEqual(r.allowances(policy, 2), r.allowances('nominal'))

    def test_threshold_by_hand(self):
        log = [(99, (True, False))]
        bill = r.m.ledger(log, r.PROFILE)
        final, worst = r.audit(log, bill)
        self.assertEqual(final, worst)
        self.assertAlmostEqual(r.margin(bill, final), 0)
        self.assertGreater(r.margin(bill, final+.01), 0)
        self.assertLess(r.margin(bill, final-.01), 0)

    def test_earlier_turnaround_can_bind(self):
        log = [(99, (False, False)), (0, (False, True))]
        final, worst = r.audit(log, r.m.ledger(log, r.PROFILE))
        self.assertGreater(worst, final)

    def test_paired_trials_and_prefixes(self):
        rows = list(r.runs(2))
        self.assertEqual(len(rows), 72)
        for row in rows:
            bound = r.SPEED if row['policy']=='nominal' else r.FLOOR
            self.assertLessEqual(row['any_abort_min_mps'], bound+1e-9)
            for v in r.SPEEDS:
                self.assertEqual(row['final_min_mps'] > v, r.margin(row, v) < 0)

    def test_bad_speed(self):
        for v in (0, -1, 2.5):
            with self.assertRaises(ValueError):
                r.allowances('distance', v)
