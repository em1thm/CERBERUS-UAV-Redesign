# CERBERUS v0.3 — Exploration / Verification

**Status:** reproducible, assumption-based research prototype; no real sensor or flight validation.

## Research question
Can a search policy with an estimated joint RGB/thermal observation model select informative reobservations and exploration actions under a fixed energy budget?

## What changed from v0.1

1. **No hidden-state access by the planner.** `select_action` receives only the current belief distribution, visit counts, vehicle position and energy budget. Hidden target, occlusion and clutter fields belong solely to the world simulator and evaluator.
2. **Eight-state joint Bayesian belief with a publicly defined spatial risk prior.** For each cell, a distribution over `(person, occlusion, heat clutter)` is updated using paired RGB and thermal measurements. This models shared latent conditions and dependence across repeated observations.
3. **Explicit exploration / verification action classification.** First observation of a cell is `explore`; later observations are `verify`.
4. **Candidate decision utility.** v0.3 adds an expected true-confirmation term and a one-time exploration bonus to expected information gain, then divides the score by modeled observation-plus-travel energy. Coefficients are declared as provisional heuristic hypotheses.
5. **Separate world and evaluation records.** Hidden labels are included only in the demo trace as `actual_target_evaluation_only` and in the optional truth overlay. They never enter action selection or belief updating.

## Mathematical model

Let the latent cell state be `X_i=(H_i,O_i,C_i)` with three binary variables: target presence, occlusion and heat clutter. The eight-state belief is `b_i(x)=P(X_i=x | z_1:t)`.

For paired binary observations `z=(z_rgb,z_thermal)`, the simulator assumes conditional independence given the full latent state:

`P(z | H,O,C) = P(z_rgb | H,O,C) × P(z_thermal | H,O,C)`.

Within the belief model, the joint observation likelihood is obtained by marginalizing the eight-state distribution, so the two modalities are *not* assumed independent given only `H`. Repeated measurements share the same persistent cell conditions.

Bayesian update:

`b'_i(x) = b_i(x) P(z | x) / sum_x b_i(x) P(z | x)`.

Target entropy `h(p)=-p log2 p-(1-p)log2(1-p)` with `p=P(H_i=1)`. Expected information gain:

`IG(i) = h(p_i) - sum_z P(z|b_i) h(P(H_i=1 | z,b_i))`.

Expected *correct* new confirmations:

`Q(i) = sum_z P(H_i=1, z|b_i) × 1[P(H_i=1 | z,b_i) >= 0.9]`.

The provisional v0.3 score is:

`U(i) = [IG(i) + 0.25 Q(i) + 0.025 1[unvisited(i)]] / E_move+observe(i)`.

The coefficients 0.25 and 0.025 are provisional heuristic weights expressed in bits-equivalent score units; no empirical justification or calibration is claimed. They require sensitivity and ablation analysis.

Safe-return constraint:

`E_used + E_move+observe(i) + E_straight-line-return(i) + E_reserve <= E_budget`.

This is a conservative budget check within the simplified energy model but not a validated flight-return guarantee in real environments.

## Baselines and fairness

- **Fixed**: serpentine coverage order with a precommitted two-look rule at each feasible cell. Its two looks allow the 0.9 confirmation threshold to be reached; no adaptive revisits.
- **Probability**: highest target belief among feasible cells.
- **Information**: highest expected entropy reduction (bits) among feasible cells.
- **CERBERUS**: weighted utility above divided by energy cost.

All policies use identical simulated sensor properties, posterior updates, feasibility constraints, and common random numbers for the same `(cell, visit, modality)` observation. Hidden difficulty affects the *world*, not the sensor priors available to the decision maker (which are held fixed across all difficulty groups; two public, synthetic high-priority zones influence the initial target prior). The 90-scenario comparison is paired by scenario.

## Limitations and priorities

- No measured RGB/thermal sensor accuracy; priors and sensitivity/false-alarm rates are chosen assumptions.
- Two modalities are assumed independent **conditional on target and latent environmental variables**; this remains an approximation.
- Cells are independently distributed and static. Occlusion and clutter are fixed in each simulated cell.
- The energy model assumes fixed flight power, straight-line motion, constant speed, constant sensing time and constant auxiliary power.
- No route collision checking, aerodynamic control, vibration, wind, geolocation error or hardware validation.
- The decision score is a **one-step lookahead heuristic**. Better multistep planners may outperform it.
- Binary per-cell confirmation is not equivalent to identifying a real person; ground-truth annotations must define an operational validation rule.
- Statistical confidence intervals, larger baselines, and ablation tests are still needed before claiming a meaningful gain.

## Reproduction

Requires Python 3.10+ and no third-party packages.

```powershell
python -m unittest discover -s tests -v
python cerberus_v03.py --trials 3 --seed 2026
python cerberus_v03.py --trials 30 --seed 2026
```

Outputs appear in `output/`; open `output/mission_viewer.html` with a browser.

## Research provenance

The synthetic 2026 context prior is visible to all four policies and also governs target placement, but no policy receives the actual target locations. The earlier v0.1 study provides historical context. Its decision function used `sensor_rates(scenario, cell)`, exposing latent simulated occlusion/clutter flags to the planner. Accordingly, v0.1 performance should **not** be presented as a controlled comparison against v0.3. New baselines in this package all obey the information-access restriction.
