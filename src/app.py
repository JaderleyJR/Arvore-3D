"""TP1 BCC327 - visualizador CCO 2D/3D e módulos didáticos de Computação Gráfica.

Código dos algoritmos: algorithms.py (implementações próprias).
Backend gráfico: GLFW + PyOpenGL (janela, primitivas, matrizes e MSAA).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from math import hypot
import sys

try:
    import glfw
    from OpenGL.GL import (
        GL_BLEND, GL_COLOR_BUFFER_BIT, GL_DEPTH_TEST, GL_LINES, GL_LINE_LOOP,
        GL_MODELVIEW, GL_MULTISAMPLE, GL_POINTS, GL_PROJECTION, GL_QUADS,
        GL_SAMPLE_BUFFERS, GL_SAMPLES, GL_SCISSOR_TEST, GL_SRC_ALPHA,
        GL_ONE_MINUS_SRC_ALPHA, glBegin, glBlendFunc, glClear,
        glClearColor, glColor3f, glDisable, glEnable, glEnd, glGetIntegerv,
        glLineWidth, glLoadIdentity, glMatrixMode, glOrtho, glPointSize,
        glRotatef, glScalef, glScissor, glTranslatef, glVertex2f, glViewport,
    )
except ImportError as exc:
    raise SystemExit(
        f"Dependência não encontrada: {exc}. Instale com: pip install -r requirements.txt"
    ) from exc

from .algorithms import (
    Rect, bresenham, scanline_fill, supersample_line,
    cohen_sutherland, liang_barsky, sutherland_hodgman,
)
from .vtk_loader import CCOModel, discover_models, read_vtk
from .viewer3d import Viewer3D
from .viewer3d_math import orbit_preset
from .drawing import (
    BG, BLUE, FRAME, GOLD, MUTED, PANEL, TEAL, WHITE,
    line, outline, polyline, quad, set_color, text,
)

MODES = [
    'ARVORE CCO 2D', 'BRESENHAM - RASTER DE RETAS',
    'SCANLINE - PREENCHIMENTO', 'ANTIALIASING - SUPERSAMPLING',
    'RECORTE DE RETAS', 'SUTHERLAND-HODGMAN - POLIGONO',
    'ARVORE CCO 3D',
]
LINE_CASES = [((2, 3), (41, 21)), ((4, 25), (37, 3)),
              ((5, 2), (14, 26)), ((43, 12), (2, 12))]
POLYGONS_GRID = [
    [(5, 4), (40, 4), (40, 15), (28, 15), (28, 26), (17, 26), (17, 15), (5, 15)],
    [(5, 5), (40, 5), (32, 12), (40, 23), (16, 28), (21, 15), (4, 19)],
]
CLIP_POLYGONS = [
    [(0.08, 0.49), (0.42, 0.12), (0.43, 0.34), (0.93, 0.34),
     (0.93, 0.67), (0.43, 0.67), (0.43, 0.88)],
    [(0.10, 0.18), (0.86, 0.17), (0.97, 0.54), (0.66, 0.87),
     (0.39, 0.49), (0.17, 0.84)],
]
CLIP_BOX = Rect(0.25, 0.25, 0.75, 0.75)
ROOT = Path(__file__).resolve().parent.parent


@dataclass
class State:
    models: list[CCOModel]
    models_3d: list[CCOModel]
    selected_3d_model: int = 0
    projection_3d: str = 'PERSPECTIVA'
    yaw_3d: float = -35.0
    pitch_3d: float = 25.0
    zoom_3d: float = 1.0
    pan_3d_x: float = 0.0
    pan_3d_y: float = 0.0
    view_3d_index: int = 3
    mouse_mode: str = ''
    selected_model: int = 0
    mode: int = 0
    demo_index: int = 0
    view_index: int = 0
    rotation: float = 0.0
    zoom: float = 1.0
    pan_x: float = 0.0
    pan_y: float = 0.0
    radius_scale: float = 0.0007
    use_colors: bool = True
    render_tubes: bool = True
    msaa: bool = True
    msaa_samples: int = 0
    clipping_method: str = 'COHEN-SUTHERLAND'
    mouse_dragging: bool = False
    last_cursor: tuple[float, float] = (0.0, 0.0)

    @property
    def tree(self) -> CCOModel:
        return self.models[self.selected_model]

    @property
    def tree3d(self) -> CCOModel:
        return self.models_3d[self.selected_3d_model]

    def reset_3d_camera(self, view: int = 3):
        # Frontal, lateral, superior e isométrica. A visão é independente da 2D.
        self.view_3d_index = view
        self.yaw_3d, self.pitch_3d = orbit_preset(view)
        self.zoom_3d = 1.0
        self.pan_3d_x = self.pan_3d_y = 0.0

    def reset_camera(self, view: int = 0):
        self.view_index = view
        self.rotation = [0.0, 45.0, 90.0][view]
        self.zoom = 1.0
        self.pan_x = self.pan_y = 0.0

    def announce_model(self, is_3d: bool = False):
        tree = self.tree3d if is_3d else self.tree
        print(f"\nMODELO {tree.path.name} | pontos={len(tree.points)} | "
              f"segmentos={len(tree.segments)} | "
              f"raio min={tree.min_radius:.7f} | max={tree.max_radius:.7f}")


def create_state() -> State:
    def load_dimension(dimension: str) -> list[CCOModel]:
        models=[]
        for path in discover_models(ROOT, dimension):
            try:
                model=read_vtk(path)
                if (dimension == '3D') != model.has_depth:
                    print(f'Aviso: dimensao de {path.name} nao corresponde a {dimension}')
                    continue
                models.append(model)
            except (OSError,ValueError) as exc:
                print(f'Aviso: nao foi possivel ler {path}: {exc}')
        return models

    models_2d = load_dimension('2D')
    models_3d = load_dimension('3D')
    if not models_2d:
        raise FileNotFoundError('Nenhum modelo 2D valido encontrado em data/ ou dados_modelos2D/')
    if not models_3d:
        print('Aviso: sem VTK 3D em data/ ou dados_modelos3D/. F7 mostrara aviso.')
    print(f'Modelos carregados: {len(models_2d)} em 2D e {len(models_3d)} em 3D.')
    return State(models=models_2d, models_3d=models_3d)


def instructions():
    print("""
=== TP1 - COMPUTACAO GRAFICA - CCO 2D E 3D ===
F1 = arvore 2D | F2 = Bresenham | F3 = Scanline | F4 = Antialiasing
F5 = Cohen/Liang | F6 = Sutherland-Hodgman | F7 = arvore 3D | ESC = sair
A/D = alternar modelos (F1/F5/F7) ou exemplos (F2/F3/F6)
2D: arrastar ESQUERDO = transladar, Q/E = rotacionar, 1/2/3 = vistas
3D: arrastar ESQUERDO = orbitar; DIREITO = transladar; roda = zoom
3D: P = ortografica/perspectiva; 1/2/3/4 = frontal/lateral/superior/isometrica
3D: Q/E ou setas esquerda/direita = azimute; setas acima/abaixo = elevacao
Em F1/F7: Z/X zoom, W/S grossura, T linhas/tubos, C cores, M MSAA, R redefinir
Recorte de retas F5: B = Liang-Barsky; H = Cohen-Sutherland
""")


def select_model(st: State, direction: int):
    st.selected_model = (st.selected_model + direction) % len(st.models)
    st.reset_camera()
    st.announce_model()


def select_3d_model(st: State, direction: int):
    if not st.models_3d:
        return
    st.selected_3d_model = (st.selected_3d_model + direction) % len(st.models_3d)
    st.reset_3d_camera()
    st.announce_model(is_3d=True)


def key_callback(st: State):
    def on_key(window, key, scancode, action, mods):
        if action not in (glfw.PRESS, glfw.REPEAT):
            return
        if key == glfw.KEY_ESCAPE:
            glfw.set_window_should_close(window, True)
            return
        if glfw.KEY_F1 <= key <= glfw.KEY_F7 and action == glfw.PRESS:
            st.mode = key - glfw.KEY_F1
            st.demo_index = 0
            print('Modo selecionado:', MODES[st.mode])
            if st.mode == 6 and st.models_3d:
                st.announce_model(is_3d=True)
            return
        if key in (glfw.KEY_A, glfw.KEY_D) and action == glfw.PRESS:
            direction = -1 if key == glfw.KEY_A else 1
            if st.mode in (0,4):
                select_model(st, direction)
            elif st.mode == 6:
                select_3d_model(st, direction)
            else:
                st.demo_index += direction
            return
        if key == glfw.KEY_M and action == glfw.PRESS:
            st.msaa = not st.msaa
            print('MSAA:', 'LIGADO' if st.msaa and st.msaa_samples else 'DESLIGADO / INDISPONIVEL')
        if st.mode == 4 and action == glfw.PRESS:
            if key == glfw.KEY_B:
                st.clipping_method = 'LIANG-BARSKY'
            elif key == glfw.KEY_H:
                st.clipping_method = 'COHEN-SUTHERLAND'
            if key in (glfw.KEY_B, glfw.KEY_H):
                print('Algoritmo de recorte:', st.clipping_method)
        if st.mode not in (0,6):
            return
        if st.mode == 6:
            if key == glfw.KEY_P and action == glfw.PRESS:
                st.projection_3d = ('ORTOGRAFICA' if st.projection_3d == 'PERSPECTIVA'
                                    else 'PERSPECTIVA')
                print('Projecao:', st.projection_3d)
            elif key == glfw.KEY_R and action == glfw.PRESS:
                st.reset_3d_camera()
            elif key in (glfw.KEY_1,glfw.KEY_2,glfw.KEY_3,glfw.KEY_4) and action == glfw.PRESS:
                st.reset_3d_camera(key-glfw.KEY_1)
            elif key in (glfw.KEY_Q,glfw.KEY_LEFT):
                st.yaw_3d -= 5.0
            elif key in (glfw.KEY_E,glfw.KEY_RIGHT):
                st.yaw_3d += 5.0
            elif key == glfw.KEY_UP:
                st.pitch_3d = min(89.0,st.pitch_3d+5.0)
            elif key == glfw.KEY_DOWN:
                st.pitch_3d = max(-89.0,st.pitch_3d-5.0)
            elif key == glfw.KEY_Z:
                st.zoom_3d = min(3.0,st.zoom_3d*1.1)
            elif key == glfw.KEY_X:
                st.zoom_3d = max(.15,st.zoom_3d/1.1)
        else:
            if key == glfw.KEY_R and action == glfw.PRESS:
                st.reset_camera()
            elif key in (glfw.KEY_1,glfw.KEY_2,glfw.KEY_3) and action == glfw.PRESS:
                st.reset_camera(key-glfw.KEY_1)
            elif key == glfw.KEY_Q:
                st.rotation += 5.0
            elif key == glfw.KEY_E:
                st.rotation -= 5.0
            elif key == glfw.KEY_Z:
                st.zoom = min(35.0,st.zoom*1.1)
            elif key == glfw.KEY_X:
                st.zoom = max(.05,st.zoom/1.1)
        if key == glfw.KEY_W:
            st.radius_scale = min(.02,st.radius_scale*1.1)
        elif key == glfw.KEY_S:
            st.radius_scale = max(.00001,st.radius_scale/1.1)
        elif key == glfw.KEY_C and action == glfw.PRESS:
            st.use_colors = not st.use_colors
        elif key == glfw.KEY_T and action == glfw.PRESS:
            st.render_tubes = not st.render_tubes
    return on_key


def cursor_callback(st: State):
    def on_cursor(window, x, y):
        oldx, oldy = st.last_cursor
        dx, dy = x-oldx, y-oldy
        if st.mode == 0 and st.mouse_mode == 'pan2d':
            ww, wh = glfw.get_window_size(window)
            fw, fh = glfw.get_framebuffer_size(window)
            st.pan_x += dx*fw/max(1,ww)
            st.pan_y -= dy*fh/max(1,wh)
        elif st.mode == 6 and st.mouse_mode == 'orbit':
            st.yaw_3d += dx*.40
            st.pitch_3d = max(-89.0,min(89.0,st.pitch_3d-dy*.40))
        elif st.mode == 6 and st.mouse_mode == 'pan3d':
            ww, wh = glfw.get_window_size(window)
            # Coordenadas da câmera: pan independente da orientação do modelo.
            scale = 2.15/max(1,wh)
            st.pan_3d_x += dx*scale
            st.pan_3d_y -= dy*scale
        st.last_cursor = (x,y)
    return on_cursor


def mouse_callback(st: State):
    def on_mouse(window, button, action, mods):
        if button not in (glfw.MOUSE_BUTTON_LEFT,glfw.MOUSE_BUTTON_RIGHT):
            return
        if action == glfw.PRESS:
            if st.mode == 0 and button == glfw.MOUSE_BUTTON_LEFT:
                st.mouse_mode = 'pan2d'
            elif st.mode == 6:
                st.mouse_mode = 'orbit' if button == glfw.MOUSE_BUTTON_LEFT else 'pan3d'
            else:
                return
            st.last_cursor = glfw.get_cursor_pos(window)
        elif action == glfw.RELEASE:
            st.mouse_mode = ''
    return on_mouse


def scroll_callback(st: State):
    def on_scroll(window, dx, dy):
        if st.mode == 0:
            st.zoom = max(.05,min(35.,st.zoom*1.1**dy))
        elif st.mode == 6:
            st.zoom_3d = max(.15,min(3.,st.zoom_3d*1.1**dy))
    return on_scroll


def content_rect(w, h):
    return (20, 78, w - 20, h - 100)


def header(w: int, h: int, st: State):
    quad(0, h - 82, w, h, (0.083, 0.12, 0.166))
    text(23, h - 32, 'TP1 CCO 2D / 3D  /  ' + MODES[st.mode], WHITE, 2.4)
    text(24, h - 58, 'F1 ARVORE 2D   F2 BRESENHAM   F3 SCANLINE   F4 AA   F5 RETAS   F6 POLIGONOS   F7 ARVORE 3D', MUTED, 1.45)
    quad(0, 0, w, 65, (0.083, 0.12, 0.166))
    if st.mode == 0:
        first = 'A/D MODELO  1/2/3 VISTAS  Q/E ROTACAO  Z/X ZOOM  M MSAA  C CORES  T PRIMITIVA'
        second = 'MOUSE ARRASTAR: TRANSLACAO   W/S: ESPESSURA    R: REDEFINIR   ESC: SAIR'
    elif st.mode == 6:
        first = 'A/D MODELO  1/2/3/4 VISTAS   P PROJECAO   Q/E ORBITAR   Z/X ZOOM   M AA'
        second = 'MOUSE ESQUERDO: ORBITA   DIREITO: TRANSLACAO   W/S RAIO  C CORES  T TUBOS/LINHAS'
    elif st.mode in (1,2,5):
        first = 'A/D: ALTERNAR EXEMPLOS   F1: VOLTAR A ARVORE   ESC: SAIR'
        second = 'ALGORITMO DIDATICO IMPLEMENTADO EM PYTHON (SEM RASTERIZACAO PRONTA)'
    elif st.mode == 3:
        first = 'ESQUERDA: SEM AA / BRESENHAM     DIREITA: COM AA / SUPERSAMPLING 8X'
        second = 'A ESPESSURA E A RETA SAO IDENTICAS; SO MUDA A COBERTURA DOS PIXELS'
    else:
        first = 'A/D: ALTERNAR MODELO    H: COHEN-SUTHERLAND    B: LIANG-BARSKY'
        second = 'ESQUERDA: ORIGINAL    DIREITA: APOS RECORTE    LINHAS VERDES = RESULTADO'
    text(20, 39, first, WHITE, 1.8)
    text(20, 15, second, MUTED, 1.7)
    return content_rect(w, h)


def color_for_radius(radius, minimum, maximum):
    t = (radius - minimum) / max(1e-15, maximum - minimum)
    # Gradiente RGB contínuo: azul (menor raio) -> ciano -> laranja (maior).
    if t < 0.5:
        a = t * 2.0
        return (0.24 + 0.12*a, 0.57 + 0.31*a, 0.98 - 0.25*a)
    a = (t - 0.5) * 2.0
    return (0.36 + 0.64*a, 0.88 - 0.22*a, 0.73 - 0.41*a)


def render_tree(rect, st: State):
    l, b, r, t = rect
    quad(l, b, r, t, PANEL)
    outline(l,b,r,t)
    model = st.tree
    cx, cy = model.center
    sx, sy = model.spans
    pixels_per_unit = min((r-l-90)/max(sx, 1e-10), (t-b-126)/max(sy,1e-10))
    zoom = max(1.0, pixels_per_unit) * 0.94 * st.zoom
    glEnable(GL_SCISSOR_TEST)
    glScissor(int(l+2), int(b+2), max(0,int(r-l-4)), max(0,int(t-b-4)))
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    glTranslatef((l+r)/2 + st.pan_x, (b+t)/2 + st.pan_y, 0)
    glRotatef(st.rotation, 0, 0, 1)
    glScalef(zoom, zoom, 1)
    glTranslatef(-cx, -cy, 0)
    if st.render_tubes:
        glBegin(GL_QUADS)
        for (i,j), raw_radius in zip(model.segments, model.radii):
            x0, y0, _ = model.points[i]
            x1, y1, _ = model.points[j]
            dx, dy = x1-x0, y1-y0
            length = hypot(dx,dy)
            if length < 1e-15:
                continue
            rx = -(dy / length) * raw_radius * st.radius_scale
            ry = (dx / length) * raw_radius * st.radius_scale
            set_color(color_for_radius(raw_radius,model.min_radius,model.max_radius)
                      if st.use_colors else TEAL)
            for x,y in ((x0+rx,y0+ry),(x0-rx,y0-ry),(x1-rx,y1-ry),(x1+rx,y1+ry)):
                glVertex2f(x,y)
        glEnd()
    else:
        glLineWidth(1.5)
        glBegin(GL_LINES)
        for (i,j), raw_radius in zip(model.segments, model.radii):
            set_color(color_for_radius(raw_radius,model.min_radius,model.max_radius)
                      if st.use_colors else TEAL)
            glVertex2f(model.points[i][0],model.points[i][1])
            glVertex2f(model.points[j][0],model.points[j][1])
        glEnd()
        glLineWidth(1.0)
    # Nós em pixels de tamanho fixo (não cresce junto com a escala do modelo).
    glPointSize(2.5)
    set_color(WHITE)
    glBegin(GL_POINTS)
    for px,py,_ in model.points:
        glVertex2f(px,py)
    glEnd()
    glLoadIdentity()
    glDisable(GL_SCISSOR_TEST)
    text(l + 20, t - 30, model.path.name, WHITE, 2.2)
    text(l + 20, t - 54,
         f'PONTOS: {len(model.points)}  SEGMENTOS: {len(model.segments)}', MUTED, 1.9)
    text(l + 20, b + 47,
         f'RAIO MIN: {model.min_radius:.7f}    RAIO MAX: {model.max_radius:.7f}', WHITE, 1.75)
    samples = st.msaa_samples if st.msaa else 0
    text(l + 20, b + 20,
         f'VISTA {st.view_index+1}  ROTACAO {st.rotation:.0f}  ZOOM {st.zoom:.2f}  '
         f'AA: {samples} AMOSTRAS   PRIMITIVA: {"TUBOS" if st.render_tubes else "LINHAS"}', MUTED, 1.75)
    # Legenda de cores.
    if st.use_colors:
        n = 54
        xbar = max(l+20, r-235)
        ybar = t-48
        for i in range(n):
            quad(xbar + i * 3.4, ybar, xbar+(i+1)*3.4, ybar+11,
                 color_for_radius(i/(n-1), 0, 1))
        text(xbar, ybar - 17, 'MENOR RAIO      MAIOR', MUTED, 1.4)


def split_rect(rect):
    l,b,r,t = rect
    mid = (l+r)*0.5
    return (l,b,mid-10,t), (mid+10,b,r,t)


def grid_draw(rect, cols, rows, filled, title_str='', start=None, end=None, polygon=None,
              pixel_color=TEAL, show_reference=True):
    l,b,r,t = rect
    quad(l,b,r,t,PANEL)
    outline(l,b,r,t)
    if title_str:
        text(l+18,t-31,title_str,WHITE,2.0)
    usable_w = r-l-38
    usable_h = t-b-96
    step = min(usable_w/cols, usable_h/rows)
    ox = (l+r-cols*step)*0.5
    oy = (b+t-rows*step)*0.5-9
    glBegin(GL_QUADS)
    for (x,y), opacity in filled.items():
        if not (0 <= x < cols and 0 <= y < rows) or opacity <= 0:
            continue
        opacity = max(0.0,min(1.0,opacity))
        mix = tuple(PANEL[i]*(1-opacity)+pixel_color[i]*opacity for i in range(3))
        set_color(mix)
        x0, y0 = ox+x*step, oy+y*step
        for vx,vy in ((x0,y0),(x0+step,y0),(x0+step,y0+step),(x0,y0+step)):
            glVertex2f(vx,vy)
    glEnd()
    if step >= 5:
        set_color((0.17,0.22,0.28))
        glBegin(GL_LINES)
        for i in range(cols+1):
            x=ox+i*step
            glVertex2f(x,oy)
            glVertex2f(x,oy+rows*step)
        for i in range(rows+1):
            y=oy+i*step
            glVertex2f(ox,y)
            glVertex2f(ox+cols*step,y)
        glEnd()
    if start and end and show_reference:
        line(ox+(start[0]+0.5)*step,oy+(start[1]+0.5)*step,
             ox+(end[0]+0.5)*step,oy+(end[1]+0.5)*step,GOLD,1.4)
    if polygon:
        polyline([(ox+x*step,oy+y*step) for x,y in polygon],GOLD,2.2)
    return ox, oy, step


def render_bresenham(rect, st):
    p0,p1 = LINE_CASES[st.demo_index % len(LINE_CASES)]
    points = bresenham(*p0,*p1)
    filled = {pixel:1.0 for pixel in points}
    grid_draw(rect,46,30,filled,
              f'EXEMPLO {st.demo_index%len(LINE_CASES)+1}: {p0} -> {p1}  |  {len(points)} PIXELS',
              start=p0,end=p1)
    l,b,r,t = rect
    sample = ' '.join(f'({x},{y})' for x,y in points[:7])
    text(l+25,b+17,'PRIMEIROS PIXELS: '+sample,MUTED,1.65)


def render_scanline(rect, st):
    polygon = POLYGONS_GRID[st.demo_index%len(POLYGONS_GRID)]
    pixels = scanline_fill(polygon)
    grid_draw(rect,46,30,{p:1.0 for p in pixels},
              f'SCANLINE: {len(pixels)} PIXELS  |  {len(polygon)} VERTICES',polygon=polygon,
              pixel_color=BLUE)
    l,b,r,t=rect
    text(l+25,b+17,'REGRA PAR/IMPAR: INTERSECOES EM Y + 0.5',MUTED,1.8)


@lru_cache(maxsize=1)
def antialiasing_example():
    # Resultado pré-calculado uma vez, para manter a interface responsiva.
    start,end = (2,3),(34,22)
    raw = {p:1.0 for p in bresenham(*start,*end)}
    samples = supersample_line((start[0]+0.5,start[1]+0.5),
                               (end[0]+0.5,end[1]+0.5),38,27,8)
    soft = {(x,y):value for y,row in enumerate(samples) for x,value in enumerate(row)
            if value>0}
    intermediate=sum(0 < v < 1 for row in samples for v in row)
    return raw, soft, intermediate


def render_antialiasing(rect, st):
    left,right = split_rect(rect)
    raw,soft,intermediate = antialiasing_example()
    grid_draw(left,38,27,raw,'SEM AA / BRESENHAM',pixel_color=TEAL,show_reference=False)
    grid_draw(right,38,27,soft,'COM AA / 8X8 AMOSTRAS',pixel_color=TEAL,show_reference=False)
    l,b,r,t=rect
    text(l+25,b+15,f'PIXELS COM COBERTURA PARCIAL (SSAA): {intermediate}',MUTED,1.6)


def normalized_tree_segments(model):
    cx,cy = model.center
    sx,sy = model.spans
    span = max(sx,sy,1e-12)
    mapped = [((p[0]-cx)/span+0.5, (p[1]-cy)/span+0.5) for p in model.points]
    return [(mapped[i],mapped[j]) for i,j in model.segments]


def normalized_to_panel(rect, point):
    l,b,r,t=rect
    # Margem ampla para tornar visível o recorte.
    inset=53
    return l+inset+point[0]*(r-l-2*inset), b+inset+point[1]*(t-b-2*inset)


def render_line_scene(panel, segments, clip_box, title, original=False):
    l,b,r,t=panel
    quad(l,b,r,t,PANEL)
    outline(l,b,r,t)
    text(l+16,t-31,title,WHITE,1.95)
    set_color(MUTED if original else TEAL)
    glLineWidth(1.25 if original else 2.2)
    glBegin(GL_LINES)
    for p0,p1 in segments:
        x0,y0=normalized_to_panel(panel,p0)
        x1,y1=normalized_to_panel(panel,p1)
        glVertex2f(x0,y0)
        glVertex2f(x1,y1)
    glEnd()
    glLineWidth(1.0)
    x0,y0=normalized_to_panel(panel,(clip_box.xmin,clip_box.ymin))
    x1,y1=normalized_to_panel(panel,(clip_box.xmax,clip_box.ymax))
    outline(x0,y0,x1,y1,GOLD,2.0)


def render_line_clipping(rect, st):
    left,right=split_rect(rect)
    segments=normalized_tree_segments(st.tree)
    algorithm=(liang_barsky if st.clipping_method=='LIANG-BARSKY' else cohen_sutherland)
    clipped=[result for a,b in segments if (result:=algorithm(a,b,CLIP_BOX)) is not None]
    render_line_scene(left,segments,CLIP_BOX,'ANTES / ARVORE ORIGINAL',original=True)
    render_line_scene(right,clipped,CLIP_BOX,'DEPOIS / '+st.clipping_method)
    l,b,r,t=rect
    text(l+24,b+15,
         f'{st.tree.path.name}  TOTAL: {len(segments)}  VISIVEIS: {len(clipped)}  ELIMINADAS: {len(segments)-len(clipped)}',
         WHITE,1.75)


def render_polygon_scene(panel, polygon, clip_box, title, before):
    l,b,r,t=panel
    quad(l,b,r,t,PANEL)
    outline(l,b,r,t)
    text(l+18,t-30,title,WHITE,1.95)
    if len(polygon) >= 3:
        if before:
            polyline([normalized_to_panel(panel,p) for p in polygon],BLUE,3.0)
        else:
            # Preenchimento usando NOSSO Scanline Fill: evita GL_POLYGON em formas côncavas.
            cols,rows=132,88
            mask=scanline_fill([(x*cols,y*rows) for x,y in polygon])
            glBegin(GL_QUADS)
            set_color((0.15,0.48,0.44))
            for x,y in mask:
                if x<0 or y<0 or x>=cols or y>=rows:
                    continue
                x0,y0=normalized_to_panel(panel,(x/cols,y/rows))
                x1,y1=normalized_to_panel(panel,((x+1)/cols,(y+1)/rows))
                for px,py in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)):
                    glVertex2f(px,py)
            glEnd()
            polyline([normalized_to_panel(panel,p) for p in polygon],TEAL,2.5)
    x0,y0=normalized_to_panel(panel,(clip_box.xmin,clip_box.ymin))
    x1,y1=normalized_to_panel(panel,(clip_box.xmax,clip_box.ymax))
    outline(x0,y0,x1,y1,GOLD,2.0)


def render_polygon_clipping(rect,st):
    left,right=split_rect(rect)
    polygon=CLIP_POLYGONS[st.demo_index%len(CLIP_POLYGONS)]
    result=sutherland_hodgman(polygon,CLIP_BOX)
    render_polygon_scene(left,polygon,CLIP_BOX,'ANTES / POLIGONO ORIGINAL',True)
    render_polygon_scene(right,result,CLIP_BOX,'DEPOIS / SUTHERLAND-HODGMAN',False)
    l,b,r,t=rect
    text(l+24,b+16,
         f'EXEMPLO {st.demo_index%len(CLIP_POLYGONS)+1}   ENTRADA: {len(polygon)} VERTICES   '
         f'SAIDA: {len(result)} VERTICES',WHITE,1.7)


def render(st: State, width: int, height: int, viewer3d: Viewer3D):
    glViewport(0,0,width,height)
    glClearColor(*BG,1)
    glClear(GL_COLOR_BUFFER_BIT)
    glDisable(GL_DEPTH_TEST)
    if st.msaa and st.msaa_samples > 0:
        glEnable(GL_MULTISAMPLE)
    else:
        glDisable(GL_MULTISAMPLE)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(0,width,0,height,-1,1)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    region=header(width,height,st)
    if st.mode==0:
        render_tree(region,st)
    elif st.mode==1:
        render_bresenham(region,st)
    elif st.mode==2:
        render_scanline(region,st)
    elif st.mode==3:
        render_antialiasing(region,st)
    elif st.mode==4:
        render_line_clipping(region,st)
    elif st.mode==5:
        render_polygon_clipping(region,st)
    else:
        viewer3d.draw(region,st,width,height)


def run():
    try:
        st=create_state()
    except (FileNotFoundError,ValueError) as exc:
        print('ERRO:',exc,file=sys.stderr)
        return 1
    if not glfw.init():
        print('ERRO: GLFW não pôde inicializar. Verifique a instalação de OpenGL/driver gráfico.',file=sys.stderr)
        return 1
    window=None
    viewer3d=Viewer3D()
    try:
        # Perfil legado/compatibilidade necessario para GL_QUADS e display lists.
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR,2)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR,1)
        glfw.window_hint(glfw.SAMPLES,4)
        glfw.window_hint(glfw.DEPTH_BITS,24)
        window=glfw.create_window(1280,800,'BCC327 - TP1 CCO',None,None)
        if not window:
            glfw.default_window_hints()
            window=glfw.create_window(1280,800,'BCC327 - TP1 CCO',None,None)
        if not window:
            print('ERRO: Não foi possível criar a janela GLFW.',file=sys.stderr)
            return 1
        glfw.make_context_current(window)
        glfw.swap_interval(1)
        if hasattr(glfw,'set_window_size_limits'):
            glfw.set_window_size_limits(window,980,640,glfw.DONT_CARE,glfw.DONT_CARE)
        glfw.set_key_callback(window,key_callback(st))
        glfw.set_cursor_pos_callback(window,cursor_callback(st))
        glfw.set_mouse_button_callback(window,mouse_callback(st))
        glfw.set_scroll_callback(window,scroll_callback(st))
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA,GL_ONE_MINUS_SRC_ALPHA)
        try:
            st.msaa_samples=int(glGetIntegerv(GL_SAMPLES)) if int(glGetIntegerv(GL_SAMPLE_BUFFERS))>0 else 0
        except Exception:
            st.msaa_samples=0
        if not st.msaa_samples:
            print('Aviso: contexto OpenGL sem MSAA. O modo F4 demonstra SSAA em software.')
        else:
            print(f'MSAA disponível: {st.msaa_samples} amostras (tecla M alterna).')
        instructions()
        st.announce_model()
        while not glfw.window_should_close(window):
            w,h=glfw.get_framebuffer_size(window)
            if w>0 and h>0:
                render(st,w,h,viewer3d)
                glfw.swap_buffers(window)
            glfw.poll_events()
        return 0
    finally:
        if window:
            viewer3d.close()
            glfw.destroy_window(window)
        glfw.terminate()
