"""Parâmetros de câmera para o visualizador 3D, sem dependências OpenGL."""


def orbit_preset(index: int) -> tuple[float, float]:
    """Azimute e elevação (graus): frontal, lateral, superior, isométrica."""
    views = ((0.0,0.0), (90.0,0.0), (0.0,89.0), (-35.0,25.0))
    if not 0 <= index < len(views):
        raise ValueError('vista 3D deve estar entre 0 e 3')
    return views[index]
