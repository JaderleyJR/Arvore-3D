"""Algoritmos didáticos implementados sem funções prontas de rasterização/recorte.

Convenções:
- Pixel (x, y) representa a célula [x, x+1] x [y, y+1].
- Em recorte, os limites da janela pertencem à região visível.
- Scanline usa o centro do pixel e a regra de interseção semiaberta
  (aresta inferior incluída e superior excluída).
"""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil, hypot, isfinite
from typing import Iterable

Point = tuple[float, float]
Segment = tuple[Point, Point]
Pixel = tuple[int, int]


@dataclass(frozen=True)
class Rect:
    xmin: float
    ymin: float
    xmax: float
    ymax: float

    def __post_init__(self):
        if not all(map(isfinite, (self.xmin, self.ymin, self.xmax, self.ymax))):
            raise ValueError("Os limites do retângulo devem ser finitos")
        if self.xmin >= self.xmax or self.ymin >= self.ymax:
            raise ValueError("Janela de recorte inválida")


def bresenham(x0: int, y0: int, x1: int, y1: int) -> list[Pixel]:
    """Rasterização inteira: todos os oito octantes; extremidades inclusas."""
    x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx - dy
    result: list[Pixel] = []
    while True:
        result.append((x0, y0))
        if x0 == x1 and y0 == y1:
            return result
        e2 = 2 * error
        if e2 > -dy:
            error -= dy
            x0 += sx
        if e2 < dx:
            error += dx
            y0 += sy


def scanline_fill(vertices: Iterable[Point]) -> set[Pixel]:
    """Preenchimento par/ímpar por scanline, adequado também a polígonos côncavos.

    Cada varredura passa pelo centro (y+0.5) e calcula interseções com
    arestas não horizontais; pares de interseções definem intervalos preenchidos.
    """
    poly = [(float(x), float(y)) for x, y in vertices]
    if len(poly) < 3:
        return set()
    if not all(isfinite(v) for point in poly for v in point):
        raise ValueError("Coordenadas não finitas")
    ys = [p[1] for p in poly]
    result: set[Pixel] = set()
    for y in range(ceil(min(ys) - 0.5), ceil(max(ys) - 0.5)):
        sample_y = y + 0.5
        intersections: list[float] = []
        for i in range(len(poly)):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % len(poly)]
            if y1 == y2:
                continue
            if min(y1, y2) <= sample_y < max(y1, y2):
                intersections.append(x1 + (sample_y - y1) * (x2 - x1) / (y2 - y1))
        intersections.sort()
        for i in range(0, len(intersections) - 1, 2):
            left, right = intersections[i], intersections[i + 1]
            for x in range(ceil(left - 0.5), ceil(right - 0.5)):
                result.add((x, y))
    return result


LEFT, RIGHT, BOTTOM, TOP = 1, 2, 4, 8


def _outcode(x: float, y: float, box: Rect) -> int:
    code = 0
    if x < box.xmin:
        code |= LEFT
    elif x > box.xmax:
        code |= RIGHT
    if y < box.ymin:
        code |= BOTTOM
    elif y > box.ymax:
        code |= TOP
    return code


def cohen_sutherland(a: Point, b: Point, box: Rect) -> Segment | None:
    """Recorte por códigos de região, com aceitação/rejeição triviais."""
    x0, y0 = map(float, a)
    x1, y1 = map(float, b)
    for _ in range(16):
        c0, c1 = _outcode(x0, y0, box), _outcode(x1, y1, box)
        if not (c0 | c1):
            return (x0, y0), (x1, y1)
        if c0 & c1:
            return None
        code = c0 if c0 else c1
        if code & TOP:
            if y1 == y0:
                return None
            x = x0 + (x1 - x0) * (box.ymax - y0) / (y1 - y0)
            y = box.ymax
        elif code & BOTTOM:
            if y1 == y0:
                return None
            x = x0 + (x1 - x0) * (box.ymin - y0) / (y1 - y0)
            y = box.ymin
        elif code & RIGHT:
            if x1 == x0:
                return None
            y = y0 + (y1 - y0) * (box.xmax - x0) / (x1 - x0)
            x = box.xmax
        else:
            if x1 == x0:
                return None
            y = y0 + (y1 - y0) * (box.xmin - x0) / (x1 - x0)
            x = box.xmin
        if code == c0:
            x0, y0 = x, y
        else:
            x1, y1 = x, y
    raise ArithmeticError("O recorte Cohen-Sutherland não convergiu")


def liang_barsky(a: Point, b: Point, box: Rect) -> Segment | None:
    """Recorte paramétrico P(t)=a+t(b-a), com 0 <= t <= 1."""
    x0, y0 = map(float, a)
    x1, y1 = map(float, b)
    dx, dy = x1 - x0, y1 - y0
    p = (-dx, dx, -dy, dy)
    q = (x0 - box.xmin, box.xmax - x0, y0 - box.ymin, box.ymax - y0)
    t_enter, t_exit = 0.0, 1.0
    for pi, qi in zip(p, q):
        if pi == 0.0:
            if qi < 0:
                return None
            continue
        t = qi / pi
        if pi < 0:
            t_enter = max(t_enter, t)
        else:
            t_exit = min(t_exit, t)
        if t_enter > t_exit:
            return None
    return ((x0 + t_enter * dx, y0 + t_enter * dy),
            (x0 + t_exit * dx, y0 + t_exit * dy))


def _intersect_axis(a: Point, b: Point, axis: int, value: float) -> Point:
    t = (value - a[axis]) / (b[axis] - a[axis])
    x = a[0] + t * (b[0] - a[0])
    y = a[1] + t * (b[1] - a[1])
    return (value, y) if axis == 0 else (x, value)


def sutherland_hodgman(vertices: Iterable[Point], box: Rect) -> list[Point]:
    """Recorta polígono contra quatro semiplanos de janela retangular convexa."""
    poly: list[Point] = [(float(x), float(y)) for x, y in vertices]
    if len(poly) < 3:
        return []
    boundaries = [
        (0, box.xmin, True), (0, box.xmax, False),
        (1, box.ymin, True), (1, box.ymax, False),
    ]
    for axis, value, greater in boundaries:
        if not poly:
            break
        out: list[Point] = []
        previous = poly[-1]
        previous_inside = previous[axis] >= value if greater else previous[axis] <= value
        for current in poly:
            current_inside = current[axis] >= value if greater else current[axis] <= value
            if previous_inside != current_inside:
                out.append(_intersect_axis(previous, current, axis, value))
            if current_inside:
                out.append(current)
            previous, previous_inside = current, current_inside
        poly = out
    # Retira vértices consecutivos duplicados (inclusive fechamento).
    cleaned: list[Point] = []
    for p in poly:
        if not cleaned or hypot(p[0] - cleaned[-1][0], p[1] - cleaned[-1][1]) > 1e-9:
            cleaned.append(p)
    if len(cleaned) > 1 and hypot(cleaned[0][0] - cleaned[-1][0],
                                  cleaned[0][1] - cleaned[-1][1]) <= 1e-9:
        cleaned.pop()
    return cleaned if len(cleaned) >= 3 else []


def supersample_line(a: Point, b: Point, width: int, height: int,
                     samples: int = 8, thickness: float = 0.94) -> list[list[float]]:
    """Supersampling manual: fração de amostras cobertas por uma linha inclinada.

    Retorna cobertura por pixel [linha y][coluna x], de 0.0 a 1.0.
    """
    if width <= 0 or height <= 0 or not 1 <= samples <= 16 or thickness <= 0:
        raise ValueError("Dimensões, amostras ou espessura inválidas")
    vx, vy = b[0] - a[0], b[1] - a[1]
    norm2 = vx * vx + vy * vy
    radius2 = (thickness * 0.5) ** 2
    result: list[list[float]] = []
    inv = 1.0 / (samples * samples)
    for y in range(height):
        row = []
        for x in range(width):
            count = 0
            for sy in range(samples):
                py = y + (sy + 0.5) / samples
                for sx in range(samples):
                    px = x + (sx + 0.5) / samples
                    t = max(0.0, min(1.0, ((px - a[0]) * vx + (py - a[1]) * vy) / norm2)) if norm2 else 0.0
                    cx, cy = a[0] + t * vx, a[1] + t * vy
                    if (px - cx) ** 2 + (py - cy) ** 2 <= radius2:
                        count += 1
            row.append(count * inv)
        result.append(row)
    return result
