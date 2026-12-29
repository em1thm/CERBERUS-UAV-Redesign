# CERBERUS | Physical test plan

**Status — proposed, no measured results.** The first experiment uses an unpowered arm. The second uses recorded timing signals on the ground. Both can proceed without flying an aircraft.

## C1. How much tip motion comes from the joint?

The [arm model](../mechanics/README.md) treats the root as a rotational spring. A tip reading alone cannot separate joint rotation from tube bending. Measure both, estimate joint compliance at two loads and predict the displacement at a third load before examining it.

**Specimen and equipment.** One identifiable 22 mm OD, 20 mm ID tube with a representative sleeve, a rigid cantilever fixture, calibrated axial force gauge or calibrated load hanger, a rigid 100 mm witness arm attached to the rotating section at the root, and three displacement indicators on an independent reference. Target 0.001 mm indicator resolution, 0.01 N force resolution and 0.1 mm length resolution. Record tube material and layup, actual diameters, joint and clamping details, mounting reference, temperature, instrument IDs and calibration dates. A different tube is a separate surrogate study.

**Boundary.** Have the lab supervisor check the fixture, retained load path and specimen rating first. Use a catch under the load, keep clear of its path and remove batteries, motors and propellers. Stop for slip, cracking, permanent set, loose indicators or unexpected movement. Do not increase force to improve resolution. A lab unable to approve this range should revise the test plan before collecting data.

### Measurement sequence

1. Measure 340 mm from the chosen support plane to the load line, and 100 mm between root and witness reading points. Put both witness readings on a rigid extension of the joint, independent of tube curvature. Align the positive axes with the applied force. Take a photo with dimensions.
2. Check zero, scale and support motion with a rigid reference. A small imposed translation should move all three channels equally. Verify the sign of a known rotation. Reposition the gauges if the reference test fails.
3. Make a working copy of [measurements.csv](measurements.csv). Use five independent removals and remounts of the same assembly. Follow the assigned order within each mount. Apply 1 and 2 N in alternating order, then 3 N as the held-out case. Tare the hanger. Unload between readings. Use the same settling interval of 10 seconds and average the next five seconds. Retain the raw readings.
4. Record the force, span, witness length and **changes from the unloaded readings** at the tip, root and end of the witness. Record the largest absolute zero shift across all three channels after unloading. If this exceeds 0.010 mm, flag the mount, investigate and repeat the full mount. Keep excluded data with reasons. Lock the 1 and 2 N readings before inspecting 3 N.
5. Record the combined non-repeatability uncertainty described below. Use one row per force, not one row per sample. Five remounts measure setup repeatability on this specimen. Testing build variability requires independently fabricated arms.

### Frozen prediction

For each load, the displacement due to rotation is

`j = (flag_tip_mm − root_mm) × span_mm / flag_mm`.

Fit the slope through zero at 1 and 2 N using the measured forces, `b = Σ(Fj)/Σ(F²)`. The 3 N tip prediction relative to its root is `FL³/(3EI) + bF`, with 70,000 N/mm² and the nominal annular second moment. The tube contribution alone is 0.1540 mm at 3 N and 340 mm.

| Residual | Question |
|---|---|
| Tip minus root, minus predicted tube and fitted joint motion | Can the two lower loads predict the held-out load? |
| Tip minus root, minus measured joint motion and predicted tube bending | Does the tube alone agree with the nominal stiffness? |

A tube mismatch points to material, section, span or clamp assumptions. If tube agreement holds but the combined prediction fails, inspect slip, hysteresis, root compliance and witness geometry. Negative joint compliance, force-dependent zero drift or an unverified fixture invalidates the interpretation even if a residual is small.

**Decision.** Apply the [uncertainty rule](UNCERTAINTY.md) separately to the two residuals. Use 0.030 mm for each, approximately one fifth of the held-out tube prediction. Both must be within tolerance for this static model to progress. The results apply to this load range. The estimated hover force of about 4.81 N lies outside it. The test gives no modal or fatigue clearance.

Run from the repository root after completing a copy of the sheet.

~~~sh
python validation/bench.py completed.csv
~~~

## C2. Does the ten-second warning reach the planner in time?

Use an isolated, unpowered controller or a lab data logger with a second timestamped channel. Replay synthetic flag and event pulses on an approved signal interface. Log flag arrival, decision read, action start/end, return command and event onset on the same clock. Verify the timing channels with a split reference pulse first. Use 10 ms resolution or better.

- Replay the [seed 8031312 case](../search-v03/WARNING.md) using the same map and policy. Include a flag arriving just before and just after a decision. Use warning leads of 0, 5, 10 and 20 seconds with onset at 115 s. Repeat each timing/lead combination five times, resetting the controller between runs. This produces 40 traces. Use [timing.csv](timing.csv) as the log header.
- Compare the first read with the first eligible decision after flag arrival. Report the worst read delay, missed flags and whether the return had already begun. Separate intentionally late controls from nominal alerts. Check the physical arrival lead using onset minus arrival and subtract the clock uncertainty.
- If any nominal alert arrives with less than 10 s of guaranteed lead or the first eligible decision misses the flag, reject the guaranteed-warning assumption for that setup. Use the always-slow comparison until a timing model with measured delays is tested. A signal replay tests latency. It leaves the availability of a real advance warning open.

## C3. What would justify a power allowance?

Request calibrated, time-aligned bus voltage, bus current, speed and phase labels from an existing supervised test rig or an authorised flight log for the same weighed configuration. No powered flight is part of this protocol. Document whether the channel includes the auxiliary electronics. Capture the separate auxiliary channel if it does not. Record tube, sleeve, mount, cable, battery and payload masses individually. Count each cable and fastener once.

Use [power_log.csv](power_log.csv). Keep five complete runs for model fitting and five later runs untouched for comparison. Preserve hover, movement, observation and return labels. Integrate simultaneous voltage times current over elapsed seconds by the trapezoidal rule, then divide by 3,600. Compare with 486.10 W in observation and 532.71 W in travel times the measured durations. Report errors by phase and run. Reject the trial 1% allowance whenever measured energy plus its expanded uncertainty exceeds 1.01 times the model prediction for a held-out phase or route. Refit phase powers on the fitting runs and repeat with new held-out logs. Without compatible measurements, the allowance stays illustrative.
