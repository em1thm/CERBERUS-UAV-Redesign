import unittest
from math import pi, sqrt, inf
import numpy as np
import arm
import modes


class ModalChecks(unittest.TestCase):
    def test_uniform_cantilever_analytic_limit(self):
        # First two roots of cos(b)*cosh(b)=-1. No lumped mass in this control.
        roots=np.array([1.8751040687,4.6940911330])
        ref=roots**2*sqrt(70e9*arm.INERTIA/modes.LINE_MASS)/(2*pi*0.34**2)
        np.testing.assert_allclose(modes.modes(.34,70,inf,0),ref,rtol=3e-5)

    def test_static_deflection_matches_previous_study(self):
        for k in (1000,5000,inf):
            K,M=modes.matrices(.34,70,k,.125)
            f=np.zeros(len(K))
            f[-2]=4.812
            displacement=np.linalg.solve(K,f)[-2]
            self.assertAlmostEqual(1000*displacement,sum(arm.beam(f[-2],.34,70,k)[1:]),places=8)

    def test_double_mesh_all_cases(self):
        rows=list(modes.study())
        self.assertEqual(len(rows),108)
        for r in rows:
            k=r['K_Nm_rad']
            fine=modes.modes(r['span_mm']/1000,r['E_GPa'],inf if k=='rigid' else k,r['tip_g']/1000,24)
            np.testing.assert_allclose([r['first_Hz'],r['second_Hz']],fine,rtol=1e-5)

    def test_spring_and_mass(self):
        def first(k,m):
            return modes.modes(.34,70,k,m)[0]
        self.assertLess(first(1000,.125),first(5000,.125))
        self.assertGreater(first(1000,.125),first(1000,.145))
        with self.assertRaises(ValueError):
            first(0,.125)

    def test_rpm(self):
        for gf,rpm in modes.BENCH:
            self.assertAlmostEqual(modes.rpm_at(gf),rpm)
        with self.assertRaises(ValueError):
            modes.rpm_at(100)
        for r in modes.study():
            self.assertAlmostEqual(r['blade_Hz'],2*r['shaft_Hz'])
