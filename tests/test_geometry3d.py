"""Testes do modo 3D sem hardware OpenGL ou ambiente gráfico.

Execute: python -m unittest discover -s tests -v
"""
import math
import unittest
from pathlib import Path

from src.geometry3d import build_geometry, cross, dot, length
from src.vtk_loader import discover_models, read_vtk
from src.viewer3d_math import orbit_preset

ROOT = Path(__file__).resolve().parent.parent


class TestVTK3D(unittest.TestCase):
    def test_6_arquivos_originais(self):
        paths = discover_models(ROOT,'3D')
        self.assertEqual(len(paths),6)
        expected=[(32,31),(64,63),(128,127),(256,255),(512,511),(1024,1023)]
        for path,(np,ns) in zip(paths,expected):
            model=read_vtk(path)
            self.assertTrue(model.has_depth)
            self.assertEqual(len(model.points),np)
            self.assertEqual(len(model.segments),ns)
            self.assertEqual(len(model.radii),ns)
            self.assertGreater(model.max_radius,model.min_radius)
            self.assertGreater(model.spans3d[2],0)
            geo=build_geometry(model)
            self.assertEqual(len(geo.points),np)
            self.assertEqual(len(geo.segments),ns)
            self.assertAlmostEqual(max(max(p[k] for p in geo.points)-min(p[k] for p in geo.points)
                                       for k in range(3)),1.0,places=10)

    def test_bases_ortonormais_e_segmentos(self):
        model=read_vtk(discover_models(ROOT,'3D')[-1])
        geometry=build_geometry(model)
        for s in geometry.segments:
            self.assertGreater(length((s.end[0]-s.start[0],
                                       s.end[1]-s.start[1],
                                       s.end[2]-s.start[2])),1e-12)
            for v in (s.axis,s.u,s.v):
                self.assertAlmostEqual(length(v),1.0,places=9)
            for a,b in ((s.axis,s.u),(s.axis,s.v),(s.u,s.v)):
                self.assertAlmostEqual(dot(a,b),0.0,places=9)
            for a,b in zip(cross(s.u,s.v),s.axis):
                self.assertAlmostEqual(a,b,places=9)

    def test_rejeita_modelo_2d_no_3d(self):
        with self.assertRaises(ValueError):
            build_geometry(read_vtk(discover_models(ROOT,'2D')[0]))

    def test_quatro_vistas_predefinidas(self):
        self.assertEqual(orbit_preset(0),(0.0,0.0))
        self.assertEqual(orbit_preset(1),(90.0,0.0))
        self.assertEqual(orbit_preset(2),(0.0,89.0))
        self.assertEqual(orbit_preset(3),(-35.0,25.0))
        with self.assertRaises(ValueError):
            orbit_preset(4)


if __name__ == '__main__':
    unittest.main()
