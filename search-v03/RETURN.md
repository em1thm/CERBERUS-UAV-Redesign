# How slow can the return flight be?

A search ends farther from home on some routes than on others. Should the drone always set aside the same extra energy for a slower return, or calculate the extra cost from its current position?

![Routes under the 3 Wh reserve rise sharply below the assumed 1.5 m/s return speed. A fixed allowance is more conservative at shorter distances.](return-speed.png)

[Open the interactive file on GitHub](return_viewer.html) · Choose **Download raw file** and open the saved HTML in a browser. Change the return speed from 1.50 to 1.25 m/s. Compare the final leg with the option to turn back earlier.

## Three rules for the same aircraft

Start with the [higher travel power case](MISSION.md). Travel draws 532.71 W at 2 m/s during search and observation draws 486.10 W. Only the ground speed on the direct return changes. The 20 Wh allocation includes 3 Wh to keep after return.

- **Cruise estimate.** Budget for a return at 2 m/s.
- **Fixed allowance.** Add 0.663 Wh to the cruise estimate from every cell. This is the extra cost of slowing from 2 to 1.5 m/s at the farthest cell centre, 26.87 m from home.
- **Distance allowance.** Calculate the return from each candidate cell at 1.5 m/s. Near home this leaves more energy available for observations.

**Check a point 12 m from home.** At 2 m/s the return takes six seconds. At 1.5 m/s it takes eight. The two extra seconds cost 532.71 × 2 / 3,600 ≈ 0.296 Wh. The fixed rule sets aside about 0.367 Wh more than the distance rule at this point.

## What the extra observations cost

| Planning rule | Mean looks | Mean recall | Below reserve at 1.50 m/s | Below reserve at 1.25 m/s |
|---|---:|---:|---:|---:|
| Cruise estimate | 21.69 | 19.26% | 292 / 360 | 352 / 360 |
| Fixed allowance | 20.72 | 18.67% | 0 / 360 | 77 / 360 |
| Distance allowance | 21.74 | 18.98% | 0 / 360 | 307 / 360 |

The distance rule gives about one extra look over the fixed rule. Across all 360 runs this adds 369 observations and seven correct confirmations, with 46 false reports under each rule. At the design speed the smallest margin above reserve shrinks from 0.1775 Wh to 0.00024 Wh. At 1.25 m/s the fixed rule has fewer shortfalls. A planner that spends almost every available watt-hour depends heavily on the assumed speed floor.

The cruise rule sometimes chooses a distant cell that blocks subsequent observations. Rejecting that move can leave room for several closer looks. Observation count and recall can therefore move in opposite directions.

## What if the search ends early?

After each observation, divide the direct return distance times travel power by 3,600 times the remaining energy above reserve. This gives the minimum ground speed in m/s for a direct return from that point. The largest such value is the minimum speed that works at **every** recorded observation point.

At 1.25 m/s, 307 distance-based routes breach reserve on the final leg. Checking all possible turnarounds raises that count to 332. The earlier choice to keep searching can move the aircraft closer to home.

## Scope and reproduction

The 90 synthetic worlds from the [mission experiment](MISSION.md) are reused under two map orientations and two search policies. Each of the three allowances produces 360 routes. The five return speeds rescore those same routes. Recall is the mean fraction of targets confirmed per run. Pooling the four settings gives them equal weight. The counts describe this grid and these paired worlds.

The slowdown is a controlled change in travel time at fixed electrical power. Modelling wind would require direction, airspeed and propulsion measurements. A direct route also assumes clear space between every cell and home.

[Summary by map and policy](output/return_summary.csv) · [1,080 route records](output/return_speed.csv.gz) · [Calculation](return_speed.py) · [Tests](tests/test_return_speed.py)

From this directory, run `python return_speed.py` followed by `python build_return_viewer.py`. The figure uses `python plot_return.py` with Matplotlib.
