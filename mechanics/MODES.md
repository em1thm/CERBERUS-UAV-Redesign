# Could a stiffer arm move a vibration mode closer to hover speed?

The static calculation favours a stiff connection. For the same arm, a stiffer connection also raises its first natural frequency. This study checks how close that frequency comes to the shaft speed estimated for hover.

![Ranges of first bending frequency and estimated shaft speed](modes.png)

[Solver](modes.py) · [108 cases](modes.csv) · [Tests](test_modes.py) · [Earlier static calculation](README.md)

## One comparison with everything else fixed

At a 340 mm effective span, 70 GPa effective modulus, 1,600 kg/m³ sleeve density and 14.5 g per propeller, the conditional aircraft mass is 4.087 kg. Interpolation of the [motor data](../02-engineering-2026/data/mn3110_kv700_4s_p12x4.csv) gives 5,021 rpm at equal thrust. This corresponds to 83.68 shaft revolutions and 167.37 blade passages per second for two blades.

| Root stiffness (N·m/rad) | Static displacement at this mass | First mode | Shaft frequency minus first mode |
|---|---:|---:|---:|
| 1,000 | 0.837 mm | 33.09 Hz | 50.59 Hz |
| 5,000 | 0.373 mm | 49.79 Hz | 33.89 Hz |
| Ideal clamp | 0.257 mm | 60.17 Hz | 23.51 Hz |

The smallest paired separation anywhere in the grid is **2.94 Hz**. It occurs at 308 mm, 90 GPa, an ideal clamp, 1,200 kg/m³ sleeves and 14.5 g propellers. The model gives 80.43 Hz versus 83.37 Hz. This case sets a priority for measurement. A separation measured in Hz alone cannot predict vibration amplitude.

## Assumptions and calculations

A uniform 22/20 mm tube is represented by 12 Euler–Bernoulli beam elements, with transverse displacement and rotation at each node. The first translation is fixed. The first rotation either has a spring or is fixed for the ideal clamp. A consistent mass matrix accounts for the tube at 1,600 kg/m³. The tip point mass combines a 99 g motor allowance, propeller and trial tip sleeve. For the example above that gives 127.79 g. The pad, wiring and distributed mass of the root fitting are omitted from this local model. The full aircraft mass used for hover comes from the separate [mass-change calculation](arm.py).

The solver uses the first two eigenvalues of $K v = \omega^2 M v$ and converts radians per second to hertz by dividing by $2\pi$. The grid crosses two spans, three moduli, three root conditions, three sleeve densities and two propeller masses. These are sensitivity inputs. No material combination has been selected.

The CSV includes the hypothetical shaft speed at which one shaft revolution per cycle would equal the first mode, and the speed at which two blade passages per revolution would equal the second mode. These conversions are kinematic. Most crossings lie outside the five recorded bench points. RPM interpolation is restricted to those points.

## Checks and decision

- The unloaded rigid cantilever agrees with the first two closed-form frequency roots within 0.003% relative error.
- Static displacement from the assembled stiffness matrix agrees with the cantilever-plus-spring calculation.
- Doubling the mesh to 24 elements changes both frequencies by less than 0.001% across the grid. This checks numerical resolution only.
- The isolated model omits hub motion, coupling to seven other arms, motor forcing, damping, rotor inertia, laminate anisotropy and flight dynamics. The next useful evidence is a measured frequency response for a representative arm and hub with the motor unpowered, including installed mass and repeatability.

**Decision.** Keep root stiffness as an explicit variable until measured. A small static deflection alone is insufficient to rank connection designs.

[Matrix reference, Duke University](https://people.duke.edu/~hpgavin/StructuralDynamics/StructuralElements.pdf)

## Reproduce

From the repository root in a Python 3.12 environment, with the [CAD dependencies](README.md) installed for the full test suite. The modal solver uses NumPy and SciPy. Matplotlib is only needed for the figure.

~~~sh
python -m pip install numpy==2.3.5 scipy==1.17.0
python mechanics/modes.py
python -m unittest discover -s mechanics -p "test_modes.py"
python mechanics/plot_modes.py
~~~

**Try it.** Predict which way the first frequency moves if the tip mass rises while the spring stays fixed. In the CSV, compare the 14.5 g and 29 g propellers within a single span, modulus, sleeve density and root condition. Explain why the hover RPM changes too.
