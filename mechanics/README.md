# An arm that fits the hub still has to carry thrust

The original octocopter model leaves 39.62 mm between adjacent rotor discs. At the other end of the same arm, the tube passes through the hub. This study follows that conflict from the CAD section to the estimated cost in hover time.

![Longitudinal cuts of the original tube and proposed two-sleeve interface](section.png)

The drawings cut through the first arm at y = 0. The upper plate passes through the side walls of the hollow tube **off the centre plane**. A single section therefore misses one of the three conflicts measured in the solid model.

[Open the proposed arm in CAD](arm_trial.step) · [Original interface solids](interfaces.step.gz) · [All eight checks](fit.csv) · [Sensitivity table](arm.csv)

## 1. Find the interference

The November assembly has 136 solids. The reduced STEP archive contains 33 in their original positions: the upper plate, eight posts and eight sets of tube, motor stand and pad. Distances are in millimetres. Unzip the gzip file for CAD inspection or read it directly with [socket_study.py](socket_study.py).

| Pair checked | Shared solid volume per arm |
|---|---:|
| Tube and upper plate | 129.61 mm³ |
| Tube and hub post | 65.19–65.20 mm³ |
| Tube and motor stand | 94.91 mm³ |

Each conflict appears on all eight arms. These pairwise volumes are geometric diagnostics. They are not additive mass corrections.

**Trial.** Keep the motor axis at radius 450 mm. Move the inboard end of the 22/20 mm tube from radius 88 to 112 mm. A root sleeve bridges the tube to the top of the plate. A second sleeve replaces the motor stand. The proposed STEP contains one tube and both sleeves. It omits fasteners and uses equal nominal bore and tube diameters.

For each of eight rotations the script checks three pairs within the trial and nine pairs against the local plate, post and motor pad. No pair exceeded 0.0001 mm³ of overlap. Four intended connections per arm had a minimum separation below 0.00001 mm. These are numerical checks. Zero minimum distance alone cannot establish contact area, retention, fit tolerance or strength.

## 2. Which matters more, the tube or the joint?

A 3.924 kg reference mass gives 4.812 N of thrust per rotor under equal loading. Use that thrust alone as the end force for an initial bending estimate. The motor axis is the load point. The effective support might lie near the plate edge at radius 110 mm or near the sleeve end at 142 mm. These are sensitivity cases.

$$
I=\frac{\pi}{64}(D^4-d^4),\qquad
\delta=\frac{FL^3}{3EI}+\frac{FL^2}{K_\theta}.
$$

The first term is cantilever bending. For the second, the root moment $FL$ rotates a spring by $FL/K_\theta$ radians. The tip then moves by approximately the rotation multiplied by $L$. The [beam formula](https://home.engineering.iastate.edu/~shermanp/STAT447/STAT%20Articles/Beam_Deflection_Formulae.pdf) assumes linear elastic response.

| Assumed span | Effective modulus | Root stiffness in N·m/rad | Predicted tip motion |
|---|---:|---:|---:|
| 340 mm | 70 GPa | Rigid | 0.247 mm |
| 340 mm | 70 GPa | 5,000 | 0.358 mm |
| 340 mm | 70 GPa | 1,000 | 0.803 mm |
| 308 mm | 70 GPa | Rigid | 0.184 mm |

The earlier portfolio estimate of about 0.29 mm is close to using the entire 362 mm tube as the free span (0.298 mm). The true support location and stiffness are unknown. The 340 mm case shows why a joint measurement could change the estimate more than shortening the free span.

## 3. Mass has a flight-time cost

The sweep reuses the [motor interpolation](../02-engineering-2026/hover.py) with 118.4 usable Wh and a 20 W auxiliary allowance. It assumes the reference mass already includes the old tube and stand at illustrative densities of 1,600 and 2,700 kg/m³. The original component budget grouped the frame and arms, so that assumption still needs reconciliation with a weighed bill of materials.

| Sleeve density in kg/m³ | Change across eight arms | Total mass | Static hover estimate |
|---|---:|---:|---:|
| Reference | — | 3.924 kg | 15.23 min |
| 1,200 | +101 g | 4.025 kg | 14.84 min |
| 1,600 | +163 g | 4.087 kg | 14.61 min |
| 2,700 | +334 g | 4.258 kg | 14.02 min |

These are alternative density inputs for solid proxy geometries. Equal geometry does not give equal structural performance across materials. The sweep holds stiffness assumptions independent of density. Results exclude fasteners, adhesive, vibration, laminate orientation, motor weight relief, manoeuvre dynamics and fatigue. The [mission study](../search-v03/MISSION.md) uses these power estimates in a separate 20 Wh local search allocation.

**Design decision.** Keep the sleeves as a packaging alternative. Measure joint rotation and installed mass before treating the concept as a viable flight assembly. A useful comparison would measure tip displacement and root angle separately, so that tube flex and connection compliance can be distinguished.

## Reproduce

From the repository root with Python 3.12 in an isolated environment. Only the sweep itself uses the standard library. The STEP export may include a new timestamp.

~~~sh
python -m pip install cadquery==2.7.0 matplotlib==3.10.8
python mechanics/socket_study.py
python mechanics/arm.py
python -m unittest discover -s mechanics
python mechanics/section.py
~~~

[Static model](arm.py) · [Regression tests](test_socket.py) · [Section generator](section.py)

**Hand check.** With $L=0.34$ m and $E=70$ GPa, solve for the rotational stiffness that makes joint motion equal to tube bending. The crossover is $K_\theta=3EI/L$, about 2,251 N·m/rad. Which term dominates below it?

Source assembly: `CERBERUS_2026_Enhanced_Complete_Assembly(1).step`. SHA-256: `8c140918ba84b8421d6d15f37e67f5264e694a4fa7a742744927c9caf843a08d`. The subset was re-exported with CadQuery and has its own checksum.
