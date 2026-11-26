"""Renderização 3D OpenGL compatível com PyOpenGL/GLFW (Windows e Linux).

Calcula cilindros manualmente a partir dos segmentos do VTK. Usa display lists
para que a rotação de modelos mais densos não exija recriar a malha em cada quadro.
A geometria / referencial está separada em geometry3d.py, que pode ser testado
sem instalar OpenGL.
"""
from __future__ import annotations

from math import cos, sin, pi

from OpenGL.GL import (
    GL_AMBIENT, GL_AMBIENT_AND_DIFFUSE, GL_COLOR_BUFFER_BIT, GL_COLOR_MATERIAL,
    GL_COMPILE, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST, GL_DIFFUSE, GL_FRONT_AND_BACK,
    GL_LIGHT0, GL_LIGHTING, GL_LINES, GL_MODELVIEW, GL_MULTISAMPLE,
    GL_NORMALIZE, GL_POINTS, GL_POSITION, GL_PROJECTION, GL_QUADS, GL_SMOOTH,
    GL_TRIANGLES, glBegin, glCallList, glClear, glColor3f, glColorMaterial,
    glDeleteLists, glDepthMask, glDisable, glEnable, glEnd, glEndList,
    glGenLists, glLightfv, glLineWidth, glLoadIdentity, glMatrixMode,
    glNewList, glNormal3f, glOrtho, glPointSize, glRotatef, glScalef, glShadeModel,
    glTranslatef, glVertex3f, glViewport,
)
from OpenGL.GLU import gluPerspective

from .drawing import PANEL, MUTED, WHITE, outline, quad, set_color, text
from .geometry3d import Geometry3D, TubeSegment, build_geometry, add_scaled
from .vtk_loader import CCOModel

# O modelo é desenhado em unidades de cena, com extensão máxima = 1.
# A câmera está a 2.9 unidades da origem, com espaço para a árvore girar.
EYE_DISTANCE = 2.9
TUBE_SIDES = 12
RING_ANGLES = tuple((cos(2*pi*k/TUBE_SIDES), sin(2*pi*k/TUBE_SIDES))
                    for k in range(TUBE_SIDES+1))


def radius_color(radius: float, low: float, high: float) -> tuple[float, float, float]:
    """Mesmo mapa RGB contínuo dos modelos 2D."""
    t = max(0.0, min(1.0, (radius-low)/max(1e-15, high-low)))
    if t < .5:
        a = t * 2
        return (.24+.12*a, .57+.31*a, .98-.25*a)
    a = (t-.5)*2
    return (.36+.64*a, .88-.22*a, .73-.41*a)


def surface_point(segment: TubeSegment, angle: tuple[float,float], r: float,
                  endpoint: bool) -> tuple[float,float,float]:
    center = segment.end if endpoint else segment.start
    c, s = angle
    return (center[0] + r*(c*segment.u[0]+s*segment.v[0]),
            center[1] + r*(c*segment.u[1]+s*segment.v[1]),
            center[2] + r*(c*segment.u[2]+s*segment.v[2]))


def surface_normal(segment: TubeSegment, angle: tuple[float,float]) -> tuple[float,float,float]:
    c, s = angle
    return (c*segment.u[0]+s*segment.v[0],
            c*segment.u[1]+s*segment.v[1],
            c*segment.u[2]+s*segment.v[2])


class Viewer3D:
    """Gerencia a malha e o desenho tridimensional (o estado fica em app.py)."""

    def __init__(self):
        self._list = 0
        self._key = None
        self._geometry: Geometry3D | None = None
        self._model_path = None

    def close(self):
        """Liberar display list ANTES de destruir o contexto GLFW."""
        if self._list:
            glDeleteLists(self._list, 1)
            self._list = 0
        self._key = None

    def _ensure_geometry(self, model: CCOModel) -> Geometry3D:
        if self._geometry is None or self._model_path != model.path:
            self._geometry = build_geometry(model)
            self._model_path = model.path
            self._key = None
        return self._geometry

    def _compile_tubes(self, model: CCOModel, geo: Geometry3D,
                       radius_scale: float, colors: bool):
        key = (model.path, round(radius_scale, 11), colors)
        if self._list and self._key == key:
            return
        self.close()
        self._list = int(glGenLists(1))
        if not self._list:
            raise RuntimeError('OpenGL nao conseguiu criar display list de tubos')
        glNewList(self._list, GL_COMPILE)
        # Laterais com normais suavizadas por vértice.
        glBegin(GL_QUADS)
        for segment in geo.segments:
            c = radius_color(segment.radius, model.min_radius, model.max_radius) if colors else (.25,.88,.76)
            glColor3f(*c)
            rad = segment.radius * radius_scale / geo.extent
            for j in range(TUBE_SIDES):
                a0, a1 = RING_ANGLES[j], RING_ANGLES[j+1]
                # Ordem anti-horária vista do lado externo.
                for angle, at_end in ((a0,False),(a1,False),(a1,True),(a0,True)):
                    glNormal3f(*surface_normal(segment, angle))
                    glVertex3f(*surface_point(segment, angle, rad, at_end))
        glEnd()
        # Tampas triangulares evitam cilindros visualmente abertos nas extremidades.
        glBegin(GL_TRIANGLES)
        for segment in geo.segments:
            c = radius_color(segment.radius, model.min_radius, model.max_radius) if colors else (.25,.88,.76)
            glColor3f(*c)
            rad = segment.radius * radius_scale / geo.extent
            ax = segment.axis
            for j in range(TUBE_SIDES):
                a0,a1 = RING_ANGLES[j],RING_ANGLES[j+1]
                glNormal3f(-ax[0],-ax[1],-ax[2])
                for point in (segment.start,
                              surface_point(segment,a1,rad,False),
                              surface_point(segment,a0,rad,False)):
                    glVertex3f(*point)
                glNormal3f(*ax)
                for point in (segment.end,
                              surface_point(segment,a0,rad,True),
                              surface_point(segment,a1,rad,True)):
                    glVertex3f(*point)
        glEnd()
        glEndList()
        self._key = key

    def _draw_tubes(self, model, geo, state):
        self._compile_tubes(model, geo, state.radius_scale, state.use_colors)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_NORMALIZE)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightfv(GL_LIGHT0, GL_AMBIENT, (.3,.3,.3,1))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (.9,.9,.9,1))
        glShadeModel(GL_SMOOTH)
        glCallList(self._list)
        glDisable(GL_LIGHTING)
        glDisable(GL_COLOR_MATERIAL)
        glDisable(GL_NORMALIZE)

    def _draw_lines(self, model, geo, state):
        glDisable(GL_LIGHTING)
        glLineWidth(1.8)
        glBegin(GL_LINES)
        for seg in geo.segments:
            glColor3f(*(radius_color(seg.radius,model.min_radius,model.max_radius)
                       if state.use_colors else (.25,.88,.76)))
            glVertex3f(*seg.start)
            glVertex3f(*seg.end)
        glEnd()
        glLineWidth(1.)

    def _draw_nodes(self, geo):
        glDisable(GL_LIGHTING)
        glPointSize(2.5)
        glColor3f(.95,.98,1.)
        glBegin(GL_POINTS)
        for p in geo.points:
            glVertex3f(*p)
        glEnd()

    def draw(self, region, state, full_width, full_height):
        """Desenha o 3D no viewport interno e restaura a projeção 2D do HUD."""
        l,b,r,t = region
        quad(l,b,r,t,PANEL)
        outline(l,b,r,t)
        if not state.models_3d:
            text(l+20,t-35,'SEM MODELOS 3D - VERIFIQUE PASTA DATA',WHITE,2.0)
            return
        model = state.tree3d
        geo = self._ensure_geometry(model)
        vw,vh = max(1,int(r-l-4)),max(1,int(t-b-4))
        glViewport(int(l+2),int(b+2),vw,vh)
        glClear(GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        aspect = vw / vh
        if state.projection_3d == 'PERSPECTIVA':
            gluPerspective(45.,aspect,.1,30.)
        else:
            half_h = 1.08
            glOrtho(-half_h*aspect,half_h*aspect,-half_h,half_h,.1,30.)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        # Iluminação fixada à câmera, para estabilidade visual ao orbitar.
        glLightfv(GL_LIGHT0,GL_POSITION,(.5,.8,1.,0.))
        glTranslatef(state.pan_3d_x, state.pan_3d_y, -EYE_DISTANCE)
        glRotatef(state.pitch_3d,1,0,0)
        glRotatef(state.yaw_3d,0,1,0)
        glScalef(state.zoom_3d,state.zoom_3d,state.zoom_3d)
        glEnable(GL_DEPTH_TEST)
        glDepthMask(True)
        if state.render_tubes:
            self._draw_tubes(model,geo,state)
        else:
            self._draw_lines(model,geo,state)
        self._draw_nodes(geo)
        glDisable(GL_DEPTH_TEST)
        # Restaurar viewport/projeção para o texto e outras telas (F1-F6).
        glViewport(0,0,full_width,full_height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0,full_width,0,full_height,-1,1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        text(l+20,t-29,model.path.name+'  |  '+state.projection_3d,WHITE,2.0)
        text(l+20,t-54,f'PONTOS: {len(model.points)}  SEGMENTOS: {len(model.segments)}',MUTED,1.85)
        text(l+20,b+48,f'RAIO MIN: {model.min_radius:.7f}    MAX: {model.max_radius:.7f}',WHITE,1.7)
        text(l+20,b+21,
             f'AZIMUTE: {state.yaw_3d:.0f}  ELEVACAO: {state.pitch_3d:.0f}  '
             f'ZOOM: {state.zoom_3d:.2f}   '
             f'{"TUBOS 3D" if state.render_tubes else "LINHAS 3D"}  '
             f'MSAA: {state.msaa_samples if state.msaa else 0}',MUTED,1.6)
