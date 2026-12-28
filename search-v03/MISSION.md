# What does a heavier arm cost the search?

A camera gets four seconds to look at a patch of ground. At 486 W, one more look costs about **0.54 Wh**, even if the aircraft stays in place. That is enough to change the last decision before the return leg.

## The return check

The planner has a 20 Wh allocation for a local search, including the trip back. It must leave 3 Wh after returning directly to the starting point. Before accepting a candidate it adds four costs to the energy spent so far.

1. Travel to the candidate at 2 m/s.
2. Hover for four seconds to observe it.
3. Fly directly back from that candidate.
4. Keep the 3 Wh reserve.

Only the first two costs are charged immediately. The planner recalculates the way home at every step. A separate calculation reconstructs the full energy bill from the recorded route.

The 20 Wh is a controlled slice of the estimated 118.4 Wh usable pack energy. It represents a search near a local starting point. The remaining pack energy has no assigned mission here.

## What if travel costs more than expected?

The trial sleeves at an assumed 1,600 kg/m³ bring the vehicle to 4.087 kg. In the nominal calculation, travel and observation both draw 486.10 W. Raising propulsion power by 10% **during travel only** gives 532.71 W, including the unchanged 20 W auxiliary load. The return leg gets the same increase.

![After replaying both plans with higher travel power, 300 of 360 nominal plans and zero of 360 revised plans fall below the reserve.](mission.png)

| Map supplied to planner | Search policy | Below reserve with nominal plan | Below reserve with higher travel cost in plan |
|---|---|---:|---:|
| Aligned | Supplied | 87 / 90 | 0 / 90 |
| Aligned | Adaptive | 75 / 90 | 0 / 90 |
| Columns reversed | Supplied | 61 / 90 | 0 / 90 |
| Columns reversed | Adaptive | 77 / 90 | 0 / 90 |

Both columns use the higher power to calculate the final bill. Only the planning assumption changes. The smallest remaining margin in the right column is **0.00266 Wh** above reserve. At 532.71 W that buys about 0.018 seconds of travel. A successful budget check this close to the limit calls for measured power and an uncertainty allowance before any flight use.

## How many observations change?

The original model used 420 W for movement and 430 W for observation. Repricing those frozen routes at the revised 3.924 kg estimate puts all 360 below reserve. Replanning at 466.56 W brings every route within budget. Here is the effect on the 90 aligned worlds using the supplied map throughout.

| Planning assumption | Travel W | Observation W | Mean looks | Mean recall | False reports, total |
|---|---:|---:|---:|---:|---:|
| Original | 420.00 | 430.00 | 26.02 | 38.40% | 20 |
| Revised aircraft, 3.924 kg | 466.56 | 466.56 | 23.41 | 36.16% | 18 |
| Sleeves, 1,200 kg/m³ | 478.63 | 478.63 | 22.76 | 35.21% | 18 |
| Sleeves, 1,600 kg/m³ | 486.10 | 486.10 | 22.47 | 34.80% | 18 |
| Sleeves, 2,700 kg/m³ | 506.65 | 506.65 | 21.32 | 33.99% | 17 |
| Sleeves, 1,600 kg/m³ with higher travel cost | 532.71 | 486.10 | 21.76 | 34.23% | 18 |

The three sleeve rows isolate the density assumption at fixed geometry. Moving from the lightest to the heaviest costs 1.44 looks on average. The original-to-revised comparison also changes how sensing power is counted.

[Arm volumes](../mechanics/arm.py) give a conditional mass change across eight arms. Dividing the new mass by eight gives the hover thrust per rotor in gram-force. The [motor curve](../02-engineering-2026/data/mn3110_kv700_4s_p12x4.csv) supplies the interpolated electrical input. Camera power is included once in the 20 W auxiliary allowance. Static hover is a proxy for slow travel. Wind, acceleration, battery sag and installation losses remain unmeasured.

## Does the preferred search policy change?

With the middle sleeve density and nominal travel power, the supplied policy leads on the aligned map (34.80% versus 18.84% recall). Reversing the columns puts the adaptive policy ahead (16.30% versus 8.57%). False reports for the supplied policy rise from 18 to 24. The adaptive policy has three in each case.

The supplied policy trusts the input map for ranking, stopping and reporting. The adaptive policy updates weights over candidate orientations to rank cells and uses a spatially uniform prior to stop and report. The [earlier replay](MAP_REPLAY.md) separates those decisions.

## Inspect the experiment

The same 90 synthetic worlds (30 per difficulty, starting seed 7042019) are reused across two map conditions, two policies and seven power profiles. That gives 2,520 runs. Each matched world shares targets and sensor draws by cell, visit and channel. The 360 comparisons per profile therefore share worlds. Recall averages the fraction of targets confirmed in each nonempty world.

- [Summary](output/mission_summary.csv) includes the lower travel cost case and paired changes from the original planner.
- [Run records](output/mission.csv.gz) store per-run energy components. `frozen_margin_wh` reprices the original route using each row's profile. `high_replay_margin_wh` reprices the row's own route using the middle-density, higher-travel profile. Compare `sleeve1600` with `travel_high` to isolate the travel assumption.
- [Code](mission.py) and [tests](tests/test_mission.py) run with Python 3.10+ from this directory using `python mission.py` and `python -m unittest discover -s tests`. Regenerate the optional figure with `python plot_mission.py` and Matplotlib.

**Check one decision by hand.** Suppose 15 Wh has been spent and the aircraft is 20 m from home. Can it look again in place? At nominal power, 14 seconds for observation and return cost 1.89 Wh, leaving 3.11 Wh. With the higher travel cost the same actions cost 2.02 Wh, leaving 2.98 Wh. The revised planner must skip that observation.
