import unittest
import inspect
from cerberus_v03 import (
    GRID, POLICIES, RESERVE_WH, Scenario, action_information,
    make_scenario, posterior, run_search, select_action, cell_target_prior,
    state_prior, state_target_probability,
)


class ModelTests(unittest.TestCase):
    def test_prior_normalized(self):
        self.assertAlmostEqual(sum(state_prior()), 1.0)
        self.assertAlmostEqual(state_target_probability(state_prior()), 0.08)

    def test_joint_bayes_normalized(self):
        prior = state_prior()
        posterior_belief, evidence = posterior(prior, (True, True))
        self.assertAlmostEqual(sum(posterior_belief), 1.0)
        self.assertTrue(0 < evidence < 1)
        self.assertGreater(state_target_probability(posterior_belief),
                           state_target_probability(prior))

    def test_second_observation_keeps_latent_uncertainty(self):
        prior = state_prior()
        p1, _ = posterior(prior, (True, False))
        p2, _ = posterior(p1, (True, False))
        self.assertAlmostEqual(sum(p2), 1.0)
        self.assertNotEqual(p1, p2)

    def test_information_gain_nonnegative(self):
        ig, true_confirm = action_information(state_prior())
        self.assertGreater(ig, 0)
        self.assertGreaterEqual(true_confirm, 0)

    def test_action_selection_has_no_hidden_world_input(self):
        beliefs = [state_prior() for _ in range(GRID * GRID)]
        visits = [0 for _ in beliefs]
        for method in POLICIES:
            action = select_action(method, beliefs, visits, (0, 0), 0, 20)
            self.assertIsNotNone(action)
            self.assertEqual(action.kind, "explore")
            self.assertTrue(0 <= action.cell < GRID * GRID)

    def test_context_prior_is_public_and_stable(self):
        self.assertEqual(cell_target_prior(25), 0.22)
        self.assertEqual(cell_target_prior(0), 0.052)
        self.assertEqual(cell_target_prior(72), 0.16)

    def test_safe_return_all_policies(self):
        s = make_scenario(2026, "hard")
        for method in POLICIES:
            result, trace = run_search(s, method, record_trace=True)
            self.assertTrue(result.safe_return, method)
            self.assertLessEqual(result.energy_wh + RESERVE_WH, 20 + 1e-9)
            self.assertEqual(result.actions, len(trace))

    def test_reproducibility(self):
        s = make_scenario(2049, "medium")
        a, trace_a = run_search(s, "cerberus", record_trace=True)
        b, trace_b = run_search(s, "cerberus", record_trace=True)
        self.assertEqual(a, b)
        self.assertEqual(trace_a, trace_b)

    def test_hidden_truth_evaluation_only(self):
        s = make_scenario(100, "easy")
        alt = Scenario(tuple(not x for x in s.targets), s.occluded, s.cluttered, s.observation_seed)
        # Initial action selection cannot depend on hidden world state.
        beliefs = [state_prior() for _ in range(GRID * GRID)]
        visits = [0] * len(beliefs)
        a = select_action("cerberus", beliefs, visits, (0, 0), 0, 20)
        b = select_action("cerberus", beliefs, visits, (0, 0), 0, 20)
        self.assertEqual(a.cell, b.cell)
        self.assertNotEqual(s.targets, alt.targets)
        parameters = set(inspect.signature(select_action).parameters)
        self.assertTrue({"policy", "beliefs", "visits", "location", "used_wh", "budget_wh"} == parameters)
        self.assertNotIn("scenario", parameters)


if __name__ == "__main__":
    unittest.main()
