import math
import unittest
import numpy as np
from measure import calculate, depth_error, vanishing_point

class Geometry(unittest.TestCase):
    def test_projection_roundtrip(self):
        # Independent camera rotation of world ground point (0,h,Z).
        h=1.65
        for z in (20,30,40,50,60):
            for deg in (-3,-1,0,1,3):
                a=math.radians(deg)
                yc=h*math.cos(a)+z*math.sin(a)
                zc=z*math.cos(a)-h*math.sin(a)
                err=depth_error(z,deg,h)
                if yc<=0: self.assertIsNone(err)
                else: self.assertAlmostEqual(err,h/(yc/zc)-z)
                self.assertAlmostEqual(depth_error(z,deg,h,deg),0)
    def test_sign_and_invalid(self):
        self.assertLess(depth_error(50,1),0)
        self.assertGreater(depth_error(50,-1),0)
        self.assertIsNone(depth_error(60,-3))
        with self.assertRaises(ValueError): vanishing_point([[0,0],[0,0],[1,0],[2,3]])
        with self.assertRaises(ValueError): vanishing_point([[0,0],[1,1],[0,1],[1,2]])
    def test_vp(self):
        p=[[100,375],[350,287.5],[1100,375],[850,287.5]]
        r=calculate(p,721.5377,172.854,1242,375)
        np.testing.assert_allclose([r['u_h'],r['v_h']],[600,200])
        self.assertAlmostEqual(r['ratio'],200/375)
        with self.assertRaises(ValueError):calculate(p,0,172,1242,375)

if __name__=='__main__':unittest.main()
