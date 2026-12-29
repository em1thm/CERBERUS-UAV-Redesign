# CERBERUS technical audit · 29 December 2026

[Physical test plan](PROTOCOL.md) · [Blank bench sheet](measurements.csv) · [Uncertainty budget](UNCERTAINTY.md) · [Recalculate](audit.py)

**Decision.** The planner needs separate estimates for timing error and power error. Treat the 1% allowance below as a sensitivity test. Retain the always-slow rule as the timing baseline while warning latency is unmeasured. Physical testing is pending.

## The return reserve depends on the power estimate

Replay the [ten-second lookahead](../search-v03/WARNING.md) with a 115 s slowdown. At the original power the smallest margin above the 3 Wh reserve is 0.001279 Wh. The corresponding route uses almost all of the 17 Wh available for movement, observation and return. At fixed duration a uniform error of just over 0.0075% exhausts that margin.

The new optional `power_factor` in [warning.py](../search-v03/warning.py) reduces the variable energy available for planning to `17 / power_factor` Wh. At 1.01 the planner budgets 16.832 Wh. The reserve remains 3 Wh. The independent replay then applies the actual multiplier to all three energy terms.

| Warning received | Actual power error | Original plan below reserve | Plan with 1% allowance below reserve |
|---|---:|---:|---:|
| 10 s before slowdown | 0% | 0 / 360 | 0 / 360 |
| 10 s before slowdown | +0.1% | 75 / 360 | 0 / 360 |
| 10 s before slowdown | +1% | 339 / 360 | 0 / 360 |
| 10 s before slowdown | +2% | 360 / 360 | 335 / 360 |
| At slowdown | +1% | 344 / 360 | 84 / 360 |

With timely warning the allowance reduces mean observations from 21.87 to 21.51. Mean recall moves from 19.25% to 19.20%. At exactly 1% error the tightest revised margin is only 0.000388 Wh. The replay assumes a common multiplicative power error and unchanged phase durations. It cannot establish a field reserve. See [all combinations](power_audit.csv).

The 360 routes reuse 90 synthetic worlds under two orientations and two policies. Each plan is recalculated when its allowance or warning changes. Repricing a plan for five actual powers keeps its decisions fixed. Counts describe paired scenarios, not flight probabilities.

## Verification record

Base revision [15f6ceb](https://github.com/em1thm/CERBERUS-UAV-Redesign/commit/15f6cebd687351c903fd882b9336d30605fa3a03). The December models were rerun in a separate copy with Python 3.12.16. All 17 generated result tables including three compressed files and both generated HTML viewers matched byte for byte. The new arm STEP export differs only in its header timestamp. After adding the optional allowance, a default run reproduced both earlier warning tables exactly.

| Check | Result and remaining limit |
|---|---|
| Propulsion | Five archived 14.8 V points agree with the [T-Motor MN3110 KV700 12×4 CF table](https://store.tmotor.com/product/mn3110-motor-navigator-type.html). Power equals voltage times current. The 99 g motor figure includes the cable. Assigning it all at the tip is a lumped-mass approximation. Weigh the propeller as an assembly. |
| Structure | Recomputed all 72 static displacements in N and mm and the smallest shaft-to-mode separation across 108 cases, 2.94 Hz. The STEP subset checks packaging. Joint stiffness, vibration amplitude and fatigue remain unmeasured. |
| Energy | Independently reconstructed all 19,440 warning ledgers from elapsed time, observations, distance and the speed transition. The 20 Wh search allocation sits inside a separate 118.4 Wh usable pack assumption. Travel to the search area remains unallocated. |
| Search | Replay assumes conditional sensor rates and known synthetic target labels for evaluation. Map alignment affects recall. Field precision, thermal clutter and sensor calibration require independent labelled observations. |

Run the [project](../README.md) and [mechanical](../mechanics/README.md) instructions to regenerate the tables, then run these checks from the repository root.

~~~sh
python validation/audit.py
python -m unittest discover -s mechanics
python -m unittest discover -s validation
cd search-v03
python -m unittest discover -s tests
~~~

These suites contain 38 search, 10 mechanical and 6 measurement-analysis tests. The bench fixtures are synthetic. The audit covers December model calculations, their exported tables and selected earlier inputs. No measured flight, live search or endurance trial has been recorded here.
