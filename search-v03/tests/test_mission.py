import unittest
import math
import mission as m

s = m.search


class EnergyTests(unittest.TestCase):
    def test_default_routes_unchanged(self):
        world = m.core.make_scenario(1234, 'medium')
        for route in m.ROUTES:
            log, energy, _ = s.fly(world, s.BASE, route)
            replay, bill = m.fly(world, s.BASE, route, m.LEGACY)
            self.assertEqual(replay, log)
            self.assertAlmostEqual(bill['remaining_wh'], 20-energy)

    def test_revisit_only_charges_one_round_trip(self):
        p = m.Profile('test', None, 360, 450)
        log = [(55, (False, False))] * 2
        bill = m.ledger(log, p)
        leg = math.hypot(*s.POSITION[55])/2 * 360/3600
        self.assertAlmostEqual(bill['movement_wh'], leg)
        self.assertAlmostEqual(bill['return_wh'], leg)
        self.assertAlmostEqual(bill['observation_wh'], 1)
        self.assertAlmostEqual(bill['margin_wh'], 16-2*leg)
        self.assertEqual(m.ledger([], p)['margin_wh'], 17)

    def test_direct_return_can_veto_every_move(self):
        planner = s.Planner(s.BASE, 'supplied', returns=[17]*len(s.CELLS))
        self.assertIsNone(planner.choose())

    def test_propulsion_only(self):
        ref = m.physical('ref')
        sleeve = m.physical('trial', 1600)
        self.assertAlmostEqual(ref.look_w, 466.56)
        self.assertAlmostEqual(sleeve.mass_g, 4086.8328032)
        self.assertAlmostEqual(m.HIGH.look_w, sleeve.look_w)
        self.assertAlmostEqual(m.HIGH.travel_w-20, 1.1*(sleeve.travel_w-20))
        self.assertAlmostEqual(sleeve.look, 486.099936384/900, places=6)
        with self.assertRaises(ValueError):
            m.Profile('bad', None, 0, 1)

    def test_matched_cases(self):
        rows = list(m.study(1))
        self.assertEqual(len(rows), 3*2*2*7)
        self.assertEqual(len(set(r['seed'] for r in rows)), 3)
        for r in rows:
            self.assertGreaterEqual(r['margin_wh'], -1e-9)
            if r['profile'] == 'legacy':
                self.assertAlmostEqual(r['margin_wh'], r['frozen_margin_wh'])
            if r['profile'] == 'travel_high':
                self.assertAlmostEqual(r['margin_wh'], r['high_replay_margin_wh'])
        summary = list(m.summarize(rows))
        self.assertEqual(len(summary), 28)
        for r in summary:
            self.assertEqual(r['better']+r['tied']+r['worse'], r['nonempty'])
