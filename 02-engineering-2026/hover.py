"""Static bench interpolation for the 12-inch octocopter. Standard library only."""
import csv
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
with (ROOT/'data/mn3110_kv700_4s_p12x4.csv').open() as f:
    curve = [(float(r['thrust_gf']), float(r['power_w'])) for r in csv.DictReader(f)]

def motor_w(gf):
    for (a, p), (b, q) in zip(curve, curve[1:]):
        if a <= gf <= b:
            return p + (gf-a)*(q-p)/(b-a)
    raise ValueError('Outside measured thrust interval')

def estimate(mass_g, aux_w=20, usable=0.80):
    if not 0 < usable <= 1 or aux_w < 0:
        raise ValueError('Check auxiliary load and usable fraction')
    gf = mass_g / 8
    watts = 8*motor_w(gf) + aux_w
    return gf, watts, 60*148*usable/watts

if __name__ == '__main__':
    assert all(math.isclose(motor_w(t), w) for t,w in curve)
    assert math.isclose(estimate(3535)[1],419.88)
    assert math.isclose(estimate(3924)[1],466.56)
    assert estimate(3924)[2] < estimate(3535)[2]
    try:
        motor_w(400)
    except ValueError:
        pass
    else:
        raise AssertionError('Extrapolation must fail')
    print('Nominal tip gap (mm)', round(900*math.sin(math.pi/8)-304.8, 2))
    with (ROOT/'hover.csv').open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['mass_g','aux_W','usable_fraction','rotor_gf','total_W','minutes'])
        for mass in (3535, 3924, 4040):
            for aux in (10, 20, 30):
                for fraction in (0.7, 0.8, 0.9):
                    result = estimate(mass, aux, fraction)
                    w.writerow([mass,aux,fraction,*[round(x,4) for x in result]])
                    if aux == 20 and fraction == 0.8:
                        print(mass, result)
