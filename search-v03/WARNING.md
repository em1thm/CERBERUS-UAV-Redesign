# Can a warning arrive too late even when it arrives early?

**[Follow-up audit](../validation/README.md)** · The results below assume the planner knows the power draw. A separate replay varies power and alert timing together.

In one simulated search the drone reads a warning at 110.63 seconds. The return slows at 115 seconds. The aircraft heads home immediately and still misses its 3 Wh reserve by 0.0105 Wh.

The mistake happened earlier, when the planner committed to the next observation.

## The decision before the alert

The [previous experiment](RETURN.md) changed the speed of the entire return. Here the drone searches at 2 m/s and flies home at 1.50 m/s until a single change to 1.25 m/s. If that change happens on the way home, the two parts of the leg have different durations. Travel power stays at 532.71 W. Each observation takes four seconds at 486.10 W.

The planner reads an alert at launch or after a completed observation. It cannot interrupt a move or an observation. The clock starts at launch. The simulator knows the change time. The planner gets only an alert flag at each decision.

**Switch on alert.** Budget the entire return at 1.50 m/s until the alert arrives, then use 1.25 m/s. This can commit energy just before the warning.

**Account for the next action.** Suppose an alert is guaranteed at least ten seconds before a slowdown. In the absence of an alert, only the next ten seconds are covered by that guarantee. Subtract the travel time to the candidate and the four-second observation. Use any remaining seconds at 1.50 m/s and charge the rest of the return at 1.25 m/s. After an alert, use 1.25 m/s throughout.

For example, a move lasting three seconds leaves only three of the ten seconds for the faster part of the return. From 12 m away, that covers 4.5 m. The last 7.5 m take six seconds. The return therefore needs nine seconds instead of eight, adding about 0.148 Wh.

## Slowdown at 115 seconds

| Rule | Below 3 Wh on return | Mean recall | False reports |
|---|---:|---:|---:|
| React when speed changes | 296 / 360 | 19.55% | 52 |
| Switch on a 5 s warning | 237 / 360 | 19.55% | 52 |
| Switch on a 10 s warning | 14 / 360 | 19.32% | 52 |
| Account for the next action, 10 s warning | 0 / 360 | 19.25% | 53 |
| Assume 1.25 m/s from launch | 0 / 360 | 19.20% | 52 |
| Expect 10 s of warning, receive none until the change | 126 / 360 | 19.40% | 53 |

The always-slow rule also keeps the reserve in every case. Its recall differs from the ten-second calculation by less than 0.05 percentage points here. Until the alert lead time is supported by measurements, the simpler rule is the stronger baseline for this model. The smallest margin for the ten-second calculation is only 0.00128 Wh in this case.

## Reconstruct the opening example

Filter the [run records](output/warning.csv.gz) to seed 8031312, reversed columns (`mirror_x`), adaptive ranking (`adaptive_gate`) and onset 115 s. Compare `lead10` and `window10`.

| Quantity | Switch on alert | Account for next action |
|---|---:|---:|
| First alert read | 110.63 s | 105.98 s |
| Observations | 17 | 18 |
| Distance home at departure | 13.93 m | 8.60 m |
| Return time | 10.27 s | 6.68 s |
| Margin above reserve | −0.0105 Wh | +0.0782 Wh |

The revised route ends closer to home. Neither route confirms a target in this world. A longer observation log alone says little about the search outcome.

## Reproduce

Run `python warning.py` from this directory. The [summary](output/warning_summary.csv) groups 19,440 evaluations by rule and onset time. Each comparison reuses 90 new synthetic worlds, two map orientations and two policies. The six onset times range from 85 to 135 seconds in ten-second steps. The nine rules share observations by world, cell, visit and channel. These repeated comparisons carry no estimate of how frequently a slowdown occurs in flight.

A real test would need time-stamped ground speed, power and alert latency. The experiment holds search speed and travel power fixed, treats the slowdown as a single step and assumes an unobstructed return.

[Planner and scoring](warning.py) · [Tests](tests/test_warning.py)
