"""Geometria 3D própria, independente de OpenGL.

Para cada segmento CCO, cria um referencial ortonormal transversal ao vaso.
Os pontos são centralizados e divididos pelo maior tamanho da caixa envolvente,
para simplificar o enquadramento nas câmeras ortográfica e perspectiva.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import sqrt

from .vtk_loader import CCOModel

Vec3 = tuple[float, float, float]


def dot(a: Vec3, b: Vec3) -> float:
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]


def cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1]*b[2] - a[2]*b[1],
            a[2]*b[0] - a[0]*b[2],
            a[0]*b[1] - a[1]*b[0])


def subtract(a: Vec3, b: Vec3) -> Vec3:
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def length(a: Vec3) -> float:
    return sqrt(dot(a, a))


def normalize(a: Vec3) -> Vec3:
    size = length(a)
    if size < 1e-15:
        raise ValueError('Vetor de comprimento nulo')
    return a[0]/size, a[1]/size, a[2]/size


def add_scaled(a: Vec3, b: Vec3, scale: float) -> Vec3:
    return a[0] + b[0]*scale, a[1] + b[1]*scale, a[2] + b[2]*scale


@dataclass(frozen=True)
class TubeSegment:
    start: Vec3
    end: Vec3
    axis: Vec3       # longitudinal ao vaso
    u: Vec3          # base perpendicular a axis
    v: Vec3          # segunda base perpendicular a axis e u
    radius: float    # valor do atributo 'raio', ainda sem escala visual


@dataclass(frozen=True)
class Geometry3D:
    points: tuple[Vec3, ...]    # centrados e normalizados
    segments: tuple[TubeSegment, ...]
    extent: float              # unidade VTK -> unidade de cena = 1 / extent


def build_geometry(model: CCOModel) -> Geometry3D:
    if not model.has_depth:
        raise ValueError('O visualizador 3D requer um modelo com variação em Z')
    center = model.center3d
    extent = max(*model.spans3d, 1e-12)
    points = tuple(
        ((p[0]-center[0])/extent, (p[1]-center[1])/extent,
         (p[2]-center[2])/extent) for p in model.points
    )
    segments: list[TubeSegment] = []
    for (i, j), radius in zip(model.segments, model.radii):
        p, q = points[i], points[j]
        delta = subtract(q, p)
        if length(delta) < 1e-14:
            continue
        axis = normalize(delta)
        # Evita quase paralelismo do referencial auxiliar com o segmento.
        reference = (0.0, 0.0, 1.0) if abs(axis[2]) < 0.9 else (0.0, 1.0, 0.0)
        u = normalize(cross(axis, reference))
        v = normalize(cross(axis, u))
        segments.append(TubeSegment(p, q, axis, u, v, radius))
    if not segments:
        raise ValueError('Modelo 3D sem segmentos de comprimento válido')
    return Geometry3D(points, tuple(segments), extent)
