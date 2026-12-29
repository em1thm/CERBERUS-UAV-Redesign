# CERBERUS | When should a rescue drone look twice?

One positive RGB and thermal reading can put the same cell at **93.70%** or **82.47%** target probability, depending on what the map said before takeoff. With a 90% threshold, the drone may leave a cell before a second verifier has enough evidence to report it.

I led the two-person BK Dalaman Drone Team in the [2021 NASA Space Apps Challenge](https://2021.spaceappschallenge.org/challenges/statements/drones-and-satellites-for-urban-development/teams/bk-dalaman-drone-team/project/). Our initial concept proposed ultrasound for rubble search. The 2026 study connects the octocopter design to a search using visible and thermal observations at the surface.

[Original concept](01-original-2021/README.md) · [Aircraft mass budget](02-engineering-2026/03-mass-and-propulsion-budget.md) · [Search model](search-v03/README.md) · [Map replay](search-v03/MAP_REPLAY.md)

[Technical audit](validation/README.md) · [Physical test plan](validation/PROTOCOL.md) · [Blank measurement sheet](validation/measurements.csv)

**[Can a warning arrive too late even when it arrives early?](search-v03/WARNING.md)** · A slowdown at 115 seconds leaves 14 of 360 simulated routes below reserve despite a ten-second alert. Accounting for the next observation closes that gap in the model. A delayed alert exposes the cost of trusting that warning.

## What if the flight home takes longer?

At a return speed of 1.5 m/s, both extra energy allowances protect the 3 Wh reserve in all 360 runs. At 1.25 m/s, the fixed allowance falls short 77 times and the distance-based allowance falls short 307 times. The latter buys about one extra observation per search.

[Compare the return rules](search-v03/RETURN.md) · [Offline flight viewer](search-v03/return_viewer.html)

## Is there enough energy for one more look?

With the trial arm sleeves, raising propulsion power by 10% during travel puts **300 of 360** simulated routes below the 3 Wh reserve after return. Planning with the higher cost keeps all 360 within budget. The closest case has just 0.00266 Wh to spare.

[Follow the calculation from arm mass to search decisions](search-v03/MISSION.md) · [Results by map and policy](search-v03/output/mission_summary.csv)

## A rotor can clear its neighbour while its arm cuts through the hub

The eight tubular arms intersect the upper plate, the hub posts and the motor stands in the original CAD assembly. A two-sleeve trial clears those local conflicts. The next question is how much mass and joint rotation it adds.

![Hub and motor interfaces before and after the design change](mechanics/section.png)

[Inspect the fit, bending and endurance estimates](mechanics/README.md) · [Download the trial arm](mechanics/arm_trial.step)

**[Does a stiffer connection always help?](mechanics/MODES.md)** In the closest of 108 model cases, the first arm mode is 80.43 Hz and the estimated shaft frequency at hover is 83.37 Hz. The 2.94 Hz gap makes that configuration a priority for measurement.

## Three decisions behind one search result

The map influences where to fly, when to stop revisiting a cell and what counts as a confirmed target. Replaying recorded observations with two verifiers isolates the final decision. A second experiment changes the stopping rule on 150 new simulated worlds.

![Adaptive ranking with two stopping rules](search-v03/replay.png)

**The trade-off.** With map columns reversed, switching the adaptive ranker's stop rule increases mean recall from 10.42% to 19.02% under the same uniform verifier. False confirmations rise from zero to four across 150 runs. With an aligned map, the original probability-guided system using the supplied map throughout reaches 37.45% recall, well above the adaptive alternative at 19.73%.

[See both comparisons, limits and a Bayes exercise](search-v03/MAP_REPLAY.md) · [Python](search-v03/map_replay.py) · [Follow-up results](search-v03/output/gate_summary.csv)

## 1. Revising the aircraft

![Fusion 360 top view of the eight-rotor concept](02-engineering-2026/top-view.png)

The 3.2 kg starting point let me [compare rotor counts](02-engineering-2026/02-multirotor-comparison.md) using ideal induced power and 10-inch rotors. The component study uses eight 12-inch rotors. At a motor radius of 450 mm, adjacent centres are 344.42 mm apart. Subtracting the 304.8 mm diameter leaves **39.62 mm** of static clearance. Blade flex and joint tolerances still need physical checks.

The CAD and payload review added 301 g for the revised sensing allowance and 88 g for the frame. A further 116 g sensitivity case covers an unresolved propeller mass interpretation.

| Scenario | Mass | Hover thrust per motor | Total input | Static hover estimate |
|---|---:|---:|---:|---:|
| Component budget | 3.535 kg | 441.9 gf | 419.88 W | 16.92 min |
| Revised packaging | 3.924 kg | 490.5 gf | 466.56 W | 15.23 min |
| Heavier propeller case | 4.040 kg | 505.0 gf | 480.48 W | 14.79 min |

The revised estimate loses 1.69 minutes. The calculation interpolates the [14.8 V motor data](02-engineering-2026/data/mn3110_kv700_4s_p12x4.csv), adds 20 W of auxiliary load and uses 80% of 148 Wh. It assumes equal loading and ignores voltage sag, installation effects, wind and manoeuvres. All masses are estimates. No flight measurements are available.

## 2. Testing the search policy

The simulation studies visible and thermal cues at the surface. Subsurface sensing remains an open question. The synthetic grid uses its own 20 Wh budget with a 3 Wh return reserve. The original experiments below use fixed action costs. The [mission study](search-v03/MISSION.md) recomputes those costs from the aircraft mass and static motor curve.

![Comparison of search policies across 90 paired scenarios](search-v03/recall.png)

Across 90 paired scenarios the simpler probability policy matched CERBERUS on recall in **every pair**. It also used slightly less energy on average (16.851 vs 16.880 Wh). For this setup I would keep the simpler policy as the baseline.

Mean scenario recall was 39.8%. Pooling detections instead gives 272 of 688 targets, or 39.5%. The first average weights every scenario equally. The second weights scenarios by their target count. CERBERUS also made 37 false confirmations. These results describe synthetic observations and cannot establish field detection performance.

## 3. What if the priority map is wrong?

I kept the target locations, occlusions, heat clutter and observation noise model fixed within each scenario. Only the initial planning map changes. Mirroring its columns or rows preserves the distribution of prior probabilities while moving the high-priority zones.

![Recall under three map alignments](search-v03/map-study.png)

| Map supplied | Probability | CERBERUS | CERBERUS wins / ties / losses |
|---|---:|---:|---:|
| Aligned | 39.72% | 39.72% | 0 / 90 / 0 |
| Columns reversed | 9.61% | 9.21% | 0 / 88 / 2 |
| Rows reversed | 11.08% | 10.94% | 0 / 89 / 1 |

The largest change comes from the map. Reversing columns costs CERBERUS **30.52 percentage points** of mean recall. Both policies use the prior for selection and confirmation, so this experiment cannot isolate which step causes the loss. The [replay study](search-v03/MAP_REPLAY.md) separates the final confirmation decision from the route and tests a change to the stopping rule.

The [540 runs](search-v03/output/map_study.csv) reuse 90 new worlds across three maps and two policies, with seed 20261228, 30 trials per difficulty and 20 Wh per flight including a 3 Wh reserve. The aligned row uses different worlds from section 2. Recall is averaged across worlds with targets. All 90 contained targets. The reflections are stress cases, not estimated probabilities of real mapping errors.

## Reproduce with Python 3.10+

~~~sh
python 02-engineering-2026/hover.py
cd search-v03
python -m unittest discover -s tests
python cerberus_v03.py --trials 30 --seed 2026
python map_study.py
python map_replay.py
python mission.py
python return_speed.py
python build_return_viewer.py
python warning.py
~~~

[Hover sensitivity](02-engineering-2026/hover.csv) · [360 runs](search-v03/output/experiment_results.csv) · [Sensor research](02-engineering-2026/07-sensor-model-and-datasets.md)

Open the generated output/mission_viewer.html locally to replay a separate demonstration scenario. It is excluded from the 90 paired comparisons.

## Project record

The original team concept dates to 2021. The December 2026 simulation extensions, CAD interface studies, tests, plots and documentation were developed with AI assistance. The mission study uses hover power as a proxy for slow travel. Flight measurements are still needed.
