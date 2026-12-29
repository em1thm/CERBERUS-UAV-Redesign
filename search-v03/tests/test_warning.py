import math
import unittest
import warning as w


class AlertTests(unittest.TestCase):
    def test_split_return(self):
        # 3 s before onset covers 4.5 m. The final 5 m take 4 s.
        self.assertAlmostEqual(w.home_seconds(9.5, 12, 15), 7)
        self.assertEqual(w.home_seconds(15, 20, 20), 12)
        self.assertEqual(w.home_seconds(15, 20, 30), 10)
        self.assertEqual(w.home_seconds(0, 20, 0), 0)
        with self.assertRaises(ValueError):
            w.home_seconds(-1, 5, 3)

    def test_next_move_and_observation_consume_warning_time(self):
        point = w.s.POSITION[99]
        costs = w.window_costs(point, 10)
        expected = 6 + (math.hypot(*point)-9)/1.25
        self.assertAlmostEqual(costs[99]*3600/w.r.PROFILE.travel_w, expected)
        self.assertAlmostEqual(w.window_costs(w.s.HOME, 10)[99], w.CAUTIOUS[99])
        for a,b,c in zip(w.NORMAL, costs, w.CAUTIOUS):
            self.assertLessEqual(a-1e-10, b)
            self.assertLessEqual(b, c+1e-10)

    def test_extremes_reproduce_static_planners(self):
        world = w.m.core.make_scenario(w.SEED, 'medium')
        for alarm, costs in [(math.inf, w.NORMAL), (0, w.CAUTIOUS)]:
            plan = w.search(world, w.s.BASE, 'supplied', alarm)
            log, bill = w.m.fly(world, w.s.BASE, 'supplied', w.r.PROFILE, return_costs=costs)
            self.assertEqual(plan['reports'], w.s.confirm(log, w.s.BASE))
            self.assertEqual(plan['steps'], len(log))
            self.assertAlmostEqual(plan['spent_wh'], bill['observation_wh']+bill['movement_wh'])

    def test_warning_arrives_before_slowdown_but_after_commitment(self):
        world = w.m.core.make_scenario(8031312, 'easy')
        supplied = tuple(w.s.BASE[i] for i in w.s.SHIFTS['mirror_x'])
        naive = w.search(world, supplied, 'adaptive_gate', 105)
        revised = w.search(world, supplied, 'adaptive_gate', 105, 10)
        self.assertTrue(105 <= naive['first_read_s'] < 115)
        self.assertAlmostEqual(w.evaluate(naive, 115, set())['margin_wh'], -.0104608, places=6)
        self.assertAlmostEqual(w.evaluate(revised, 115, set())['margin_wh'], .078185, places=6)

    def test_common_alert_time_gives_same_decisions(self):
        cases = list(w.runs(1))
        self.assertEqual(len(cases), 3*2*2*6*9)
        seen = {}
        for row in cases:
            if row['policy'] in ('always', 'window10', 'window20'):
                self.assertGreaterEqual(row['margin_wh'], -w.r.EPS)
            if row['policy'] in ('react', 'lead10', 'lead20'):
                alarm = row['onset_s'] - w.LEADS[row['policy']]
                key = (row['seed'], row['orientation'], row['route'], alarm)
                path = (row['departure_s'], row['distance_m'], row['correct'], row['steps'])
                self.assertEqual(path, seen.setdefault(key, path))


class PowerAllowanceTests(unittest.TestCase):
    def test_power_allowance_preserves_fixed_reserve(self):
        for seed in (8031261,8031312,8231267):
            world = w.m.core.make_scenario(seed,'easy')
            plan = w.search(world,w.s.BASE,'supplied',105,10,power_factor=1.01)
            home = w.home_seconds(plan['distance_m'],plan['departure_s'],115)
            spent = plan['spent_wh'] + home*w.r.PROFILE.travel_w/3600
            self.assertGreaterEqual(20-1.01*spent,3-1e-9)

    def test_invalid_allowance(self):
        for factor in (0.98, math.nan, math.inf):
            with self.assertRaises(ValueError):
                w.search(None, w.s.BASE, 'supplied', 10, power_factor=factor)
