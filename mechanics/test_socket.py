from pathlib import Path
import unittest
import cadquery as cq
import socket_study as cad
import arm


class ArmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old = cad.load_parts()
        cls.trial = cad.design()

    def test_all_eight_intersections_and_contacts(self):
        rows=list(cad.evaluate(self.old,self.trial))
        self.assertEqual(len(rows),8)
        self.assertTrue(all(min(r[1:4])>60 and max(r[4:])<0.0001 for r in rows))

    def test_step_round_trip(self):
        parts = cq.importers.importStep(str(Path(__file__).with_name('arm_trial.step'))).val().Solids()
        self.assertEqual(len(parts),3)
        for v,w in zip(sorted(s.Volume() for s in parts),sorted(s.Volume() for s in self.trial)):
            self.assertAlmostEqual(v,w,places=3)

    def test_volume_inputs(self):
        for shape,volume in zip([self.old[9],self.old[10],*self.trial],
                                [arm.OLD_TUBE,arm.OLD_STAND,arm.NEW_TUBE,arm.ROOT_SOCKET,arm.TIP_SOCKET]):
            self.assertAlmostEqual(shape.Volume(),volume,places=3)

    def test_compliance(self):
        self.assertAlmostEqual(arm.beam(1,0.4)[1]/arm.beam(1,0.2)[1],8)
        self.assertEqual(arm.beam(1,0.4)[2],0)
        self.assertAlmostEqual(arm.beam(1,0.4,70,1000)[2],0.16)
        with self.assertRaises(ValueError):
            arm.beam(1,0.3,70,0)

    def test_mass_to_power(self):
        rows=list(arm.sweep())
        self.assertEqual(len(rows),72)
        self.assertAlmostEqual(rows[0]['hover_w'],466.56)
        self.assertTrue(all(a['hover_min']>b['hover_min'] for a,b in zip(rows,rows[18:])))
