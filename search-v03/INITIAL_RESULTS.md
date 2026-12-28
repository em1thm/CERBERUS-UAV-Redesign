# CERBERUS v0.3 — Initial Synthetic Experiment

*Reproducibility record; generated November 2026.*

Command:

```bash
python cerberus_v03.py --trials 30 --seed 2026
```

90 scenarios = 30 per difficulty (easy, medium, hard); 4 policies = 360 policy/scenario records. The simulation uses an equal 20 Wh budget, including 3 Wh reserve, a 10x10-cell grid and a synthetic public prior with two priority regions.

| Policy | Mean recall | Mean correct confirmations / Wh | Mean false confirmations per scenario | Mean total energy (Wh) | Mean Brier |
|---|---:|---:|---:|---:|---:|
| Fixed coverage (two looks/cell) | 0.027 | 0.0133 | 0.022 | 16.714 | 0.064 |
| Probability guided | 0.398 | 0.1793 | 0.411 | 16.851 | 0.046 |
| Information gain | 0.390 | 0.1758 | 0.411 | 16.870 | 0.046 |
| CERBERUS v0.3 | 0.398 | 0.1790 | 0.411 | 16.880 | 0.046 |

Key comparisons across **paired** scenarios:

- CERBERUS vs probability-guided: mean recall difference = **0.000**. Both methods had identical recall in all 90 scenarios, while CERBERUS used slightly more energy on average.
- CERBERUS vs information gain: mean recall difference = **+0.008** (0.8 percentage points). Of 90 paired scenarios, 7 favour CERBERUS, 2 favour information gain, and 81 show equal recall.
- The fixed baseline has a different precommitted coverage pattern and spends many observations in low-priority zones; the public spatial prior was deliberately designed to create priority differences. A stronger fixed baseline with a different starting point, sensor sweep width or revisit schedule should be tested.
- No real UAV or sensor measurements have been used. The results do **not** establish an original algorithmic performance advantage or statistical significance.

**Decision:** The principal v0.3 result is a corrected methodology, including no hidden-state leakage and coherent beliefs over correlated measurements. Detecting an actual performance gain will require improved test scenarios, pre-registered weights, a more realistic energy model, stronger baselines, and a separate held-out evaluation set.

The scenario records are available in `output/experiment_results.csv`. The offline example and action trace are `output/mission_viewer.html` and `output/demo_trace.csv`.
