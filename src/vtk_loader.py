"""Leitor próprio de VTK legado ASCII/POLYDATA para árvores CCO.

Não depende de VTK/PyVista. Lê POINTS, LINES e CELL_DATA/SCALARS raio.
A coordenada Z é preservada e o visualizador permite modelos 2D e 3D.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from math import isfinite


@dataclass(frozen=True)
class CCOModel:
    path: Path
    points: tuple[tuple[float, float, float], ...]
    segments: tuple[tuple[int, int], ...]
    radii: tuple[float, ...]

    @property
    def min_radius(self) -> float:
        return min(self.radii)

    @property
    def max_radius(self) -> float:
        return max(self.radii)

    @property
    def center(self) -> tuple[float, float]:
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0

    @property
    def spans(self) -> tuple[float, float]:
        xs, ys = [p[0] for p in self.points], [p[1] for p in self.points]
        return max(xs) - min(xs), max(ys) - min(ys)

    @property
    def center3d(self) -> tuple[float, float, float]:
        """Centro da caixa envolvente 3D (coordenadas VTK originais)."""
        return tuple(
            (min(p[k] for p in self.points) + max(p[k] for p in self.points)) / 2.0
            for k in range(3)
        )

    @property
    def spans3d(self) -> tuple[float, float, float]:
        return tuple(
            max(p[k] for p in self.points) - min(p[k] for p in self.points)
            for k in range(3)
        )

    @property
    def has_depth(self) -> bool:
        return self.spans3d[2] > 1e-10


def read_vtk(filename: str | Path) -> CCOModel:
    path = Path(filename)
    raw = path.read_text(encoding="utf-8-sig")
    rows = raw.splitlines()
    if len(rows) < 4 or rows[2].strip().upper() != "ASCII":
        raise ValueError(f"{path.name}: somente VTK legado ASCII é suportado")
    tokens = raw.split()
    upper = [t.upper() for t in tokens]
    try:
        dataset_index = upper.index("DATASET")
        if upper[dataset_index + 1] != "POLYDATA":
            raise ValueError("dataset não é POLYDATA")
        index = upper.index("POINTS", dataset_index)
        point_count = int(tokens[index + 1])
        if point_count < 2:
            raise ValueError("modelo sem pontos suficientes")
        cursor = index + 3  # POINTS quantidade tipo
        coordinates = tuple(float(tokens[cursor + j]) for j in range(point_count * 3))
        points = tuple((coordinates[3 * j], coordinates[3 * j + 1], coordinates[3 * j + 2])
                       for j in range(point_count))
        if not all(isfinite(v) for v in coordinates):
            raise ValueError("pontos inválidos")

        index = upper.index("LINES", cursor + point_count * 3)
        cell_count = int(tokens[index + 1])
        expected_size = int(tokens[index + 2])
        cursor = index + 3
        start = cursor
        segments: list[tuple[int, int]] = []
        owners: list[int] = []
        for cell in range(cell_count):
            size = int(tokens[cursor])
            cursor += 1
            if size < 2:
                raise ValueError("linha com menos de dois pontos")
            indices = [int(tokens[cursor + j]) for j in range(size)]
            cursor += size
            if not all(0 <= k < point_count for k in indices):
                raise ValueError("índice de ponto fora dos limites")
            for j in range(size - 1):
                segments.append((indices[j], indices[j + 1]))
                owners.append(cell)
        if cursor - start != expected_size:
            raise ValueError("tamanho da seção LINES inconsistente")
        if not segments:
            raise ValueError("modelo sem segmentos")

        index = upper.index("CELL_DATA", cursor)
        if int(tokens[index + 1]) != cell_count:
            raise ValueError("CELL_DATA não corresponde às linhas")
        cursor = index + 2
        radius_start = None
        while cursor < len(tokens):
            if upper[cursor] == "SCALARS" and cursor + 2 < len(tokens) and tokens[cursor + 1].lower() == "raio":
                num_components = 1
                next_index = cursor + 3
                if next_index < len(tokens) and upper[next_index] != "LOOKUP_TABLE":
                    num_components = int(tokens[next_index])
                    next_index += 1
                if num_components != 1 or upper[next_index] != "LOOKUP_TABLE":
                    raise ValueError("O atributo raio deve ser escalar e possuir LOOKUP_TABLE")
                radius_start = next_index + 2
                break
            cursor += 1
        if radius_start is None:
            raise ValueError("SCALARS raio não encontrado em CELL_DATA")
        cell_radii = [float(tokens[radius_start + j]) for j in range(cell_count)]
        if not all(isfinite(r) and r > 0 for r in cell_radii):
            raise ValueError("raios ausentes, negativos, nulos ou inválidos")
        radii = tuple(cell_radii[c] for c in owners)
        return CCOModel(path, points, tuple(segments), radii)
    except (IndexError, ValueError) as exc:
        raise ValueError(f"VTK inválido ({path.name}): {exc}") from exc


def discover_models(project_root: str | Path, dimension: str) -> list[Path]:
    """Encontra os VTK por dimensão em data/ ou em pastas originais do professor.

    A busca parte da pasta deste projeto e não depende do diretório de execução.
    """
    if dimension not in ('2D', '3D'):
        raise ValueError("dimension deve ser '2D' ou '3D'")
    root = Path(project_root)
    expected_folder = f'dados_modelos{dimension}'
    folders = [root / 'data', root / expected_folder, root,
               Path.cwd() / expected_folder, Path.cwd()]
    found: dict[str, Path] = {}
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in folder.glob(f'tree{dimension}*.vtk'):
            found.setdefault(path.name, path.resolve())
    return [found[name] for name in sorted(found)]


def discover_2d_models(project_root: str | Path) -> list[Path]:
    """Mantida como compatibilidade com os testes e módulos 2D anteriores."""
    return discover_models(project_root, '2D')


def discover_3d_models(project_root: str | Path) -> list[Path]:
    return discover_models(project_root, '3D')
