"""Small-deflection modal screen for one arm. SI units inside the solver."""
import csv
from math import pi, inf, isfinite
from itertools import product
import numpy as np
from scipy.linalg import eigh
from arm import ROOT, INERTIA, TIP_SOCKET, mass_delta_g

AREA = pi*(0.022**2 - 0.020**2)/4
LINE_MASS = AREA*1600
with (ROOT.parent/'02-engineering-2026/data/mn3110_kv700_4s_p12x4.csv').open() as f:
    BENCH = [(float(r['thrust_gf']),float(r['rpm'])) for r in csv.DictReader(f)]


def matrices(length, e_gpa, spring, tip_kg, elements=12):
    """Cubic Hermite interpolation with transverse translation and rotation per node."""
    if elements < 1 or min(length,e_gpa,spring)<=0 or tip_kg<0:
        raise ValueError('Invalid element count, geometry, stiffness or mass')
    h=length/elements
    k=e_gpa*1e9*INERTIA/h**3*np.array([
        [12,6*h,-12,6*h],[6*h,4*h*h,-6*h,2*h*h],
        [-12,-6*h,12,-6*h],[6*h,2*h*h,-6*h,4*h*h]])
    m=LINE_MASS*h/420*np.array([
        [156,22*h,54,-13*h],[22*h,4*h*h,13*h,-3*h*h],
        [54,13*h,156,-22*h],[-13*h,-3*h*h,-22*h,4*h*h]])
    size=2*(elements+1)
    K=np.zeros((size,size))
    M=np.zeros_like(K)
    for j in range(elements):
        s=slice(2*j,2*j+4)
        K[s,s]+=k
        M[s,s]+=m
    M[-2,-2]+=tip_kg
    # Remove root translation in all cases. Remove rotation only for an ideal clamp.
    skip=2
    if isfinite(spring):
        K[1,1]+=spring
        skip=1
    return K[skip:,skip:],M[skip:,skip:]


def modes(length,e_gpa,spring,tip_kg,elements=12):
    K,M=matrices(length,e_gpa,spring,tip_kg,elements)
    w2=eigh(K,M,eigvals_only=True,subset_by_index=(0,1))
    if w2[0]<=0:
        raise ArithmeticError('Non-positive eigenvalue')
    return np.sqrt(w2)/(2*pi)


def rpm_at(gf):
    for (a,u),(b,v) in zip(BENCH,BENCH[1:]):
        if a<=gf<=b:
            return u+(v-u)*(gf-a)/(b-a)
    raise ValueError('Outside the bench thrust interval')


def study():
    for span,e,k,rho,prop in product((308,340),(50,70,90),(1000,5000,inf),
                                      (1200,1600,2700),(14.5,29.0)):
        # 3.924 kg reference already includes 14.5 g per propeller.
        grams=3924+mass_delta_g(rho)+8*(prop-14.5)
        tip_g=99+prop+TIP_SOCKET*rho*1e-6
        rpm=rpm_at(grams/8)
        f1,f2=modes(span/1000,e,k,tip_g/1000)
        yield dict(span_mm=span,E_GPa=e,K_Nm_rad=k if isfinite(k) else 'rigid',
                   sleeve_density=rho,prop_g=prop,tip_g=tip_g,mass_g=grams,
                   hover_rpm=rpm,shaft_Hz=rpm/60,blade_Hz=rpm/30,
                   first_Hz=f1,second_Hz=f2,
                   first_crossing_rpm=60*f1,second_blade_crossing_rpm=30*f2)


if __name__=='__main__':
    rows=list(study())
    with (ROOT/'modes.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k:round(float(v),6) if isinstance(v,float) else v for k,v in row.items()})
