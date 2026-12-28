import unittest
from map_study import MAPS,run
from cerberus_v03 import GRID,run_search,make_scenario

class MapTests(unittest.TestCase):
    def test_permutations(self):
        for indices in MAPS.values():
            self.assertEqual(sorted(indices),list(range(GRID**2)))
            self.assertTrue(all(indices[j]==i for i,j in enumerate(indices)))
        self.assertEqual(MAPS['mirror_x'][0],GRID-1)
        self.assertEqual(MAPS['mirror_y'][0],GRID*(GRID-1))

    def test_identity_preserves_trace(self):
        world=make_scenario(11,'medium')
        self.assertEqual(run_search(world,'cerberus',record_trace=True),
                         run_search(world,'cerberus',record_trace=True,prior_map=MAPS['aligned']))

    def test_duplicate_indices(self):
        with self.assertRaises(ValueError):
            run_search(make_scenario(0,'easy'),'cerberus',prior_map=[0]*GRID**2)

    def test_paired_world(self):
        rows=list(run(1))
        self.assertEqual(len(rows),18)
        for seed in {r['seed'] for r in rows}:
            group=[r for r in rows if r['seed']==seed]
            self.assertEqual(len(group),6)
            self.assertEqual(len({r['targets'] for r in group}),1)
