import unittest
import map_replay as exp
import cerberus_v03 as m


class ReplayTests(unittest.TestCase):
    def test_reference_matches_original_probability_policy(self):
        world = m.make_scenario(1234,'medium')
        for mapping in exp.SHIFTS.values():
            supplied = tuple(exp.BASE[i] for i in mapping)
            original, trace = m.run_search(world,'probability',prior_map=mapping,record_trace=True)
            log,energy,_ = exp.fly(world,supplied,'supplied')
            self.assertEqual(log,[(t.cell,(t.rgb_positive,t.thermal_positive)) for t in trace])
            self.assertAlmostEqual(energy,original.energy_wh)
            self.assertEqual(len(exp.confirm(log,supplied)),
                             original.correct_confirmations+original.false_confirmations)

    def test_threshold_crossing_and_revisit(self):
        z = (True, True)
        supplied = exp.Planner(exp.BASE,'supplied')
        gate = exp.Planner(exp.BASE,'supplied_gate')
        for planner in (supplied,gate):
            planner.record(25,z)
        self.assertNotEqual(supplied.choose(),25)
        self.assertEqual(gate.choose(),25)
        self.assertAlmostEqual(gate.risks[0][25],0.9370424158)
        self.assertAlmostEqual(m.state_target_probability(gate.verifier[25]),0.8247490699)
        gate.record(25,z)
        self.assertNotEqual(gate.choose(),25)

    def test_orientation_weight_uses_conditional_evidence(self):
        planner = exp.Planner(exp.BASE,'adaptive')
        i=25
        priors = [grid[i] for grid in planner.maps]
        before = planner.weights[:]
        z = (True,False)
        for _ in range(2):
            planner.record(i,z)
        # Two repeated observations share the same hidden cell state.
        likelihood = m.LIKELIHOODS[m.OUTCOMES.index(z)]
        evidence = [w*sum(p*l*l for p,l in zip(prior,likelihood))
                    for prior,w in zip(priors,before)]
        for post,e in zip(planner.weights,evidence):
            self.assertAlmostEqual(post,e/sum(evidence))

    def test_flat_input_and_out_of_family_error(self):
        self.assertAlmostEqual(m.state_target_probability(exp.FLAT),0.08188)
        shifted = tuple(exp.BASE[i] for i in exp.SHIFTS['shift_3'])
        self.assertNotIn(list(exp.BASE),exp.hypotheses(shifted))
        world=m.make_scenario(101,'hard')
        self.assertEqual(exp.fly(world,exp.BASE,'flat'),exp.fly(world,shifted,'flat'))

    def test_route_is_independent_of_unseen_labels(self):
        from unittest.mock import patch
        world=m.make_scenario(102,'easy')
        other=m.Scenario(tuple(not x for x in world.targets),world.occluded,
                         world.cluttered,world.observation_seed)
        with patch.object(m,'observe',return_value=False):
            for route in exp.FOLLOW_UP:
                self.assertEqual(exp.fly(world,exp.BASE,route),exp.fly(other,exp.BASE,route))

    def test_empty_log_and_unknown_route(self):
        self.assertEqual(exp.confirm([], exp.BASE),set())
        with self.assertRaises(ValueError):
            exp.Planner(exp.BASE,'other')

    def test_energy_and_no_double_count(self):
        for r in exp.study(trials=1,routes=exp.FOLLOW_UP):
            self.assertLessEqual(r['energy_wh']+m.RESERVE_WH,exp.BUDGET+1e-6)
            self.assertLessEqual(r['targets_seen'],r['targets'])
            for prior in ('flat','supplied'):
                self.assertLessEqual(r[prior+'_tp'],r['targets_seen'])
                self.assertLessEqual(r[prior+'_tp']+r[prior+'_fp'],r['seen'])
