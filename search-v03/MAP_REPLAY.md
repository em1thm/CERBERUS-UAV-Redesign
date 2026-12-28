# When should a search drone stop checking a cell?

A map can influence three decisions. Where should the drone look next? When should it stop looking at a cell? When is the evidence strong enough to report a target? A single confidence threshold can hide how these decisions interact.

[Python experiment](map_replay.py) · [First study](output/map_summary.csv) · [Follow-up](output/gate_summary.csv) · [Tests](tests/test_map_replay.py)

## 1. A one-observation counterexample

Consider cell 25 in the 10 by 10 grid. The supplied map gives this cell a 22% target probability. A second verifier starts every cell at the same probability, **8.188%**, the spatial mean of the supplied map. Both receive one positive RGB observation and one positive thermal observation in the same visit.

| Starting belief | After one double positive | After two double positives |
|---|---:|---:|
| Priority cell, 22% | 93.70% | 99.77% |
| Uniform verifier, 8.188% | 82.47% | 99.28% |

At a 90% threshold the map-based planner can retire the cell after one visit. An evaluator that requires evidence independent of the cell's map priority would still need another visit. The drone may move away before that evidence exists. A *uniform* verifier still uses a prior, with no location-specific preference.

The posterior after observation $z$ follows Bayes' rule. Here $x$ represents the eight combinations of target presence, occlusion and heat clutter.

$$
b'(x)=\frac{P(z\mid x)b(x)}{\sum_y P(z\mid y)b(y)}
$$

Repeated visits update all eight state probabilities. Persistent clutter makes the second reading dependent on the first after marginalising the hidden state. The [unit test](tests/test_map_replay.py) checks this against the likelihood of a two-reading sequence.

## 2. Separate route selection from confirmation

The synthetic UAV has a 20 Wh allocation, including 3 Wh for reserve after return. It can visit a cell up to three times. Each run logs cell IDs and paired sensor outcomes. Two offline verifiers replay the **same log**, one using the supplied prior and one using the uniform prior. The second pass cannot change the route. Changing the online stopping rule in a new run can.

The initial comparison uses four ranking rules, each selecting the feasible cell with the highest posterior. Ties favour lower travel cost, then smaller cell index.

| Rule | Prior used to rank candidate cells |
|---|---|
| Supplied | Trust the supplied map |
| Flat | Use the same 8.188% everywhere |
| Mixture | Combine the supplied map and its column and row reflections with fixed weights 0.50, 0.25, 0.25 |
| Adaptive | Begin with the same weights and update them using each observation |

For each candidate map $h$, the planner maintains a separate belief for every cell. The predictive probability of the next observation at cell $i$ is $L_h=\sum_x b_{hi}(x)P(z\mid x)$. The map weights update using

$$
w'_h=\frac{w_h L_h}{\sum_j w_j L_j}.
$$

The planner only receives the supplied map and observations. It does not receive an alignment label. The simulator tests correct alignment, two reflections and a cyclic three-column shift. The shift is outside the candidate family. These are controlled errors with identical distributions of starting probabilities, not a model of real map registration errors.

**Discovery run.** In 150 worlds with an aligned map, the supplied rule visited cells containing 48.28% of targets on average. Replaying the same routes produced 38.53% recall with map-based confirmation and 2.39% with uniform confirmation. False confirmations fell from 25 to zero. This prompted the stopping-rule test below. [Per-run records](output/map_replay.csv)

## 3. Change only the rule for ending revisits

The follow-up uses 150 new worlds. Each of the supplied, fixed-mixture and adaptive rankers runs twice. In the standard version, the ranker's posterior determines whether a cell has reached 90%. In the version marked `_gate`, the uniform verifier makes this decision. The visit cap and energy constraints still apply. The ranking formula is identical within each pair. Later observations and routes can diverge.

![Paired adaptive search results](replay.png)

Both columns below use **uniform final confirmation** and adaptive ranking. Each interval is a descriptive paired bootstrap interval for the change in mean recall, in percentage points.

| Supplied map | Ranking-based stop | Uniform stop | Change in points [95% interval] | False confirmations before → after |
|---|---:|---:|---:|---:|
| Aligned | 10.30% | 19.73% | +9.43 [7.04, 11.84] | 1 → 2 |
| Columns reversed | 10.42% | 19.02% | +8.61 [6.91, 10.40] | 0 → 4 |
| Rows reversed | 9.93% | 19.32% | +9.39 [7.47, 11.29] | 1 → 4 |
| Cyclic shift | 6.68% | 11.42% | +4.74 [3.51, 6.07] | 1 → 1 |

**What would justify changing the complete system?** Compare the original probability-guided pipeline (supplied map for all three decisions) with adaptive ranking plus uniform stopping and confirmation. This comparison changes multiple components, so it cannot isolate the effect of the stopping rule.

| Map | Original recall | Alternative recall | Original false alerts | Alternative false alerts |
|---|---:|---:|---:|---:|
| Aligned | 37.45% | 19.73% | 32 | 2 |
| Columns reversed | 10.21% | 19.02% | 38 | 4 |
| Rows reversed | 10.39% | 19.32% | 43 | 4 |
| Cyclic shift | 15.19% | 11.42% | 47 | 1 |

With a reliable map, the simpler original policy recovers more targets. In both reflection tests, the alternative recovers more and raises fewer false alerts. The cyclic shift exposes the limit of a reflection-only model. A fixed mixture with uniform stopping also outperforms the adaptive version on the aligned map (21.71% vs 19.73%). No single policy wins across conditions.

## 4. Audit the comparison

- **Sample.** 50 easy, 50 medium and 50 hard worlds per phase. The first phase uses seed 391071 and the second 910177. Within each phase, the same 150 worlds are reused across conditions. The two phases generate 2,400 and 3,600 runs, respectively. The independent unit for the paired comparison is the world. All worlds in these files have at least one target.
- **Pairing.** Target placement, occlusion and clutter are fixed within each world. The same cell, visit number and sensor channel receive the same random draw. Different trajectories can sample different cells.
- **Metrics.** Recall is the mean across worlds of correctly confirmed targets divided by all true targets in that world. False alerts are totals over 150 runs per row. The return cost is included. The CSV field `seen_pct` counts targets visited at least once, whether detected or missed.
- **Uncertainty.** The script resamples paired differences 2,000 times within difficulty strata with seed 7141. Intervals describe variability in this simulator and exclude sensor-model error. No multiple-comparison correction is applied. In the summary CSVs the `reference` column identifies each paired baseline.
- **Limits.** The grid, rates and travel model are synthetic. Motion, geolocation drift, camera geometry, real sensor calibration and dynamic hazards are open problems. A 90% model posterior does not imply 90% field precision. The original ultrasound idea remains separate from this surface-search study.
- **Next test.** Compare partial map offsets on independent scenes and report a curve of recall against false alerts per flight at matched thresholds or matched alert budgets. A rescue operator would need this trade-off before using any policy.

[Follow-up records](output/gate_replay.csv) · [Model and sensor assumptions](README.md) · [Research notes](../02-engineering-2026/05-related-work.md)

## 5. Reproduce and learn

From `search-v03`, run the first two commands with Python 3.10+. The optional third command requires Matplotlib.

~~~sh
python map_replay.py
python -m unittest discover -s tests
python plot_replay.py
~~~

**Prediction exercise.** Before running this snippet, decide which belief can retire cell 25 after the first double positive. Then change the threshold on paper to 95%. Would either stop after one visit?

~~~python
from map_replay import BASE, FLAT, update
from cerberus_v03 import state_target_probability
for prior in (BASE[25], FLAT):
    after, evidence = update(prior, (True, True))
    print(round(state_target_probability(after), 4))
~~~

<details><summary>Check the prediction</summary>

The printed values are 0.9370 and 0.8247. Only the first crosses 0.90. Neither reaches 0.95. Crossing the threshold makes the cell ineligible for another visit. Falling below it keeps the cell eligible, subject to the energy budget, score and visit limit.

</details>

**Research context.** [Rongbin Lin, UAV Intelligent Path Planning for Wilderness Search and Rescue](https://scholarsarchive.byu.edu/etd/1759/) describes probabilistic maps and the uncertainty of prior estimates. The contribution tested here is the paired replay of ranking, stopping and reporting choices on this particular grid. The experiment uses established Bayesian updates.
