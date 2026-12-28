# CERBERUS | How much search can a drone afford?

In 2021, I led the two-person BK Dalaman Drone Team in the [NASA Space Apps Challenge](https://2021.spaceappschallenge.org/challenges/statements/drones-and-satellites-for-urban-development/teams/bk-dalaman-drone-team/project/). We proposed using ultrasound to look beneath rubble. Revisiting the design in 2026 raised two questions. How long could the aircraft hover with a realistic payload? Which observations would be worth spending energy on?

[Original concept](01-original-2021/README.md) · [Mass budget](02-engineering-2026/03-mass-and-propulsion-budget.md) · [Search model](search-v03/README.md) · [Experiment results](search-v03/INITIAL_RESULTS.md)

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

The simulation studies visible and thermal cues at the surface. Subsurface sensing remains an open question. The synthetic grid uses its own 20 Wh budget with a 3 Wh return reserve. Linking its action costs to aircraft measurements is a separate experiment.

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

The largest change comes from the map. Reversing columns costs CERBERUS **30.52 percentage points** of mean recall. Both policies use the prior for selection and confirmation, so this experiment cannot isolate which step causes the loss. The next experiment should vary these inputs independently.

The [540 runs](search-v03/output/map_study.csv) reuse 90 new worlds across three maps and two policies, with seed 20261228, 30 trials per difficulty and 20 Wh per flight including a 3 Wh reserve. The aligned row uses different worlds from section 2. Recall is averaged across worlds with targets. All 90 contained targets. The reflections are stress cases, not estimated probabilities of real mapping errors.

## Reproduce with Python 3.10+

~~~sh
python 02-engineering-2026/hover.py
cd search-v03
python -m unittest discover -s tests
python cerberus_v03.py --trials 30 --seed 2026
python map_study.py
~~~

[Hover sensitivity](02-engineering-2026/hover.csv) · [360 runs](search-v03/output/experiment_results.csv) · [Sensor research](02-engineering-2026/07-sensor-model-and-datasets.md)

Open the generated output/mission_viewer.html locally to replay a separate demonstration scenario. It is excluded from the 90 paired comparisons.
