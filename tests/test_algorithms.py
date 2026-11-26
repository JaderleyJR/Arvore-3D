"""Testes independentes de OpenGL. Execute: python -m unittest discover -s tests -v"""
import math
import random
import unittest

from src.algorithms import (
    Rect, bresenham, scanline_fill, cohen_sutherland,
    liang_barsky, sutherland_hodgman, supersample_line,
)
from src.vtk_loader import discover_2d_models, read_vtk
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestBresenham(unittest.TestCase):
    def test_8_octantes_e_reta_degenerada(self):
        for a,b in [((0,0),(7,3)),((0,0),(3,7)),((0,0),(-7,3)),
                    ((0,0),(-3,7)),((0,0),(-7,-3)),((0,0),(-3,-7)),
                    ((0,0),(7,-3)),((0,0),(3,-7)),((0,0),(0,0)),
                    ((0,0),(0,5)),((1,1),(8,1))]:
            pixels=bresenham(*a,*b)
            self.assertEqual(pixels[0],a)
            self.assertEqual(pixels[-1],b)
            self.assertEqual(len(pixels),max(abs(b[0]-a[0]),abs(b[1]-a[1]))+1)
            for p,q in zip(pixels,pixels[1:]):
                self.assertLessEqual(max(abs(q[0]-p[0]),abs(q[1]-p[1])),1)

    def test_exemplo_numerico(self):
        self.assertEqual(bresenham(0,0,5,2), [(0,0),(1,0),(2,1),(3,1),(4,2),(5,2)])


class TestScanline(unittest.TestCase):
    def test_rectangulo(self):
        p=[(1,1),(5,1),(5,4),(1,4)]
        self.assertEqual(scanline_fill(p), {(x,y) for x in range(1,5) for y in range(1,4)})

    def test_forma_concava_com_entalhe(self):
        p=[(0,0),(6,0),(6,6),(4,6),(4,2),(2,2),(2,6),(0,6)]
        pixels=scanline_fill(p)
        self.assertIn((1,4),pixels)
        self.assertIn((5,4),pixels)
        self.assertNotIn((3,4),pixels)
        self.assertIn((3,1),pixels)

    def test_linhas_horizontais_e_poligono_vazio(self):
        self.assertEqual(scanline_fill([]),set())
        self.assertEqual(scanline_fill([(0,0),(3,0),(4,0)]),set())


class TestLineClipping(unittest.TestCase):
    box=Rect(0,0,10,10)

    def test_casos_deterministicos(self):
        examples=[
            (((-5,5),(15,5)),((0,5),(10,5))),
            (((5,-5),(5,15)),((5,0),(5,10))),
            (((-1,-1),(11,11)),((0,0),(10,10))),
            (((2,2),(8,8)),((2,2),(8,8))),
            (((-3,11),(-1,15)),None),
            (((-4,5),(-1,5)),None),
            (((-1,0),(3,0)),((0,0),(3,0))),
            (((5,5),(5,5)),((5,5),(5,5))),
            (((-1,-1),(-1,-1)),None),
        ]
        for (a,b), expected in examples:
            for algo in (cohen_sutherland,liang_barsky):
                result=algo(a,b,self.box)
                if expected is None:
                    self.assertIsNone(result)
                else:
                    self.assertIsNotNone(result)
                    for p,q in zip(result,expected):
                        for u,v in zip(p,q):
                            self.assertAlmostEqual(u,v,places=8)

    def test_2000_segmentos_aleatorios_coincidem(self):
        rng=random.Random(2026)
        for _ in range(2000):
            a=(rng.uniform(-10,20),rng.uniform(-10,20))
            b=(rng.uniform(-10,20),rng.uniform(-10,20))
            c=cohen_sutherland(a,b,self.box)
            l=liang_barsky(a,b,self.box)
            self.assertEqual(c is None, l is None)
            if c is not None:
                for p,q in zip(c,l):
                    self.assertAlmostEqual(p[0],q[0],places=7)
                    self.assertAlmostEqual(p[1],q[1],places=7)
                    self.assertGreaterEqual(p[0],-1e-8)
                    self.assertLessEqual(p[0],10+1e-8)
                    self.assertGreaterEqual(p[1],-1e-8)
                    self.assertLessEqual(p[1],10+1e-8)


class TestPolygonClipping(unittest.TestCase):
    def test_quadrado_maior_que_janela(self):
        result=sutherland_hodgman([(-2,-2),(12,-2),(12,12),(-2,12)],Rect(0,0,10,10))
        self.assertEqual(len(result),4)
        self.assertEqual(set(result),{(0,0),(10,0),(10,10),(0,10)})

    def test_totalmente_fora(self):
        self.assertEqual(sutherland_hodgman([(-5,-5),(-3,-5),(-4,-3)],Rect(0,0,10,10)),[])

    def test_todos_vertices_dentro(self):
        polygon=[(2,2),(8,2),(5,8)]
        self.assertEqual(sutherland_hodgman(polygon,Rect(0,0,10,10)),polygon)

    def test_resultado_dentro_ao_recortar_concavo(self):
        polygon=[(0.1,0.5),(0.4,0.1),(0.9,0.5),(0.4,0.9),(0.5,0.5)]
        box=Rect(0.25,0.25,0.75,0.75)
        result=sutherland_hodgman(polygon,box)
        self.assertGreaterEqual(len(result),3)
        for x,y in result:
            self.assertTrue(box.xmin-1e-8<=x<=box.xmax+1e-8)
            self.assertTrue(box.ymin-1e-8<=y<=box.ymax+1e-8)


class TestSSAA(unittest.TestCase):
    def test_cobertura_parcial(self):
        mat=supersample_line((2.5,2.5),(24.5,17.5),27,20,8)
        flat=[v for row in mat for v in row]
        self.assertTrue(all(0<=v<=1 for v in flat))
        self.assertTrue(any(0<v<1 for v in flat))
        self.assertTrue(any(v==0 for v in flat))
        self.assertGreater(sum(flat),0)

    def test_entrada_invalida(self):
        with self.assertRaises(ValueError):
            supersample_line((0,0),(1,1),3,3,0)


class TestVTK(unittest.TestCase):
    def test_todos_os_arquivos_do_professor(self):
        files=discover_2d_models(ROOT)
        self.assertEqual(len(files),6)
        expected=[(16,15),(32,31),(64,63),(128,127),(256,255),(512,511)]
        for path,(np,ns) in zip(files,expected):
            data=read_vtk(path)
            self.assertEqual(len(data.points),np)
            self.assertEqual(len(data.segments),ns)
            self.assertEqual(len(data.radii),ns)
            self.assertGreater(data.min_radius,0)
            self.assertGreater(data.max_radius,data.min_radius)
            self.assertTrue(all(z==0 for x,y,z in data.points))
            for a,b in data.segments:
                self.assertTrue(0<=a<np and 0<=b<np)


if __name__=='__main__':
    unittest.main()
