"""Static sensitivity and *conditional* mass deltas. Python 3.10+, SI unless labelled."""
from pathlib import Path
from math import pi, inf
import csv
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'02-engineering-2026'))
from hover import estimate

INERTIA = pi*(0.022**4 - 0.020**4)/64
# Volumes in mm^3 per arm, measured with CadQuery. Checked against the model in tests.
OLD_TUBE, OLD_STAND = 23882.387, 3053.628
NEW_TUBE, ROOT_SOCKET, TIP_SOCKET = 22299.025, 10527.729, 8929.943


def beam(force_n, span_m, e_gpa=70, joint_nm_rad=inf):
    """Euler-Bernoulli beam and optional rotational spring at the assumed root."""
    if min(span_m, e_gpa, joint_nm_rad)<=0:
        raise ValueError('Positive length and stiffness required')
    moment=force_n*span_m
    elastic=force_n*span_m**3/(3*e_gpa*1e9*INERTIA)
    rotation=moment/joint_nm_rad
    return moment, 1000*elastic, 1000*span_m*rotation


def mass_delta_g(socket_density, tube_density=1600, old_stand_density=2700):
    """kg/m^3 multiplied by mm^3, converted to grams across eight arms."""
    return 8*((NEW_TUBE-OLD_TUBE)*tube_density+
              (ROOT_SOCKET+TIP_SOCKET)*socket_density-OLD_STAND*old_stand_density)*1e-6


def sweep():
    for rho in (None,1200,1600,2700):
        delta=0 if rho is None else mass_delta_g(rho)
        grams=3924+delta
        gf,watts,minutes=estimate(grams)
        force=grams/1000*9.81/8
        for radius in (110,142):
            for e in (50,70,90):
                for k in (inf,5000,1000):
                    moment,elastic,joint=beam(force,(450-radius)/1000,e,k)
                    yield dict(socket_density_kg_m3=rho or 'reference',delta_g=delta,
                               mass_g=grams,hover_per_rotor_gf=gf,
                               hover_w=watts,hover_min=minutes,root_radius_mm=radius,
                               effective_E_GPa=e,K_Nm_rad=k if k!=inf else 'rigid',
                               moment_Nm=moment,beam_mm=elastic,root_rotation_mm=joint,
                               total_mm=elastic+joint)


if __name__=='__main__':
    rows=list(sweep())
    with (ROOT/'arm.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(v,6) if isinstance(v,float) else v for k,v in row.items()})
