# src/gl/billboard.py
# Класс SphereNode: сфера + текстовый билборд, ориентированный на камеру.
# Зависимости: PyQt6, pyqtgraph, PyOpenGL, numpy

from PyQt6 import QtGui
import numpy as np
import pyqtgraph.opengl as pgl
from OpenGL import GL
from PyQt6.QtGui import QImage, QPainter, QFont, QColor
from gl.util import qimage_from_path
from PyQt6.QtCore import Qt
import pyqtgraph as pg

def qimage_for_text(text: str, font_family="Sans", size=14, padding=8, color=(255,255,255,255), bg=(0,0,0,0)):
    """
    Создаёт QImage с отрисованным текстом. Возвращает QImage (Format_RGBA8888).
    """
    # Prepare font to compute bounding box
    font = QFont(font_family, size)
    metrics = QtGui.QFontMetrics(font)
    rect = metrics.boundingRect(text)
    w = rect.width() + padding*2
    h = rect.height() + padding*2
    # Ensure power-of-two or any size is fine for modern GL
    img = QImage(w, h, QImage.Format.Format_RGBA8888)
    img.fill(QColor(*bg))  # transparent or specific background
    painter = QPainter(img)
    painter.setFont(font)
    painter.setPen(QColor(*color))
    painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
    painter.drawText(padding, h - padding - metrics.descent(), text)
    painter.end()
    return img

class SphereNode:
    """
    Комбинация: GLMeshItem (сфера) + текстурированный квад (лейбл) который всегда "смотрит" на камеру.
    API:
      - SphereNode(pos=(x,y,z), radius=1.0, label="Title")
      - add_to_view(view) / remove_from_view(view)
      - update_label_text(new_text)
      - paint_label(camera_pos)  # вызывается внешне перед рендером кадра или таймером
    """ 
    def __init__(self, pos=(0,0,0), radius=0.9, label="Node"):
        super().__init__()
        self.pos = np.array(pos, dtype=float)
        self.radius = float(radius)
        self.label = label
        self._create_sphere_mesh()
        self._create_label_items()

    def _create_sphere_mesh(self, stacks=12, slices=16):
        """
        Формируем MeshData сферы и GLMeshItem.
        """
        verts = []
        faces = []
        for i in range(stacks+1):
            phi = np.pi * i / stacks
            for j in range(slices+1):
                theta = 2.0 * np.pi * j / slices
                x = self.radius * np.sin(phi) * np.cos(theta)
                y = self.radius * np.sin(phi) * np.sin(theta)
                z = self.radius * np.cos(phi)
                verts.append((x, y, z))
        # индексы
        def idx(i,j): return i*(slices+1) + j
        for i in range(stacks):
            for j in range(slices):
                a = idx(i, j)
                b = idx(i+1, j)
                c = idx(i+1, j+1)
                d = idx(i, j+1)
                faces.append((a,b,c))
                faces.append((a,c,d))
        verts = np.array(verts, dtype=float)
        faces = np.array(faces, dtype=int)
        try:
            meshdata = pgl.MeshData(vertexes=verts, faces=faces)
        except TypeError:
            meshdata = pgl.MeshData(verts, faces)
        self.mesh = pgl.GLMeshItem(meshdata=meshdata, smooth=True, color=(0.2,0.5,0.9,1.0), shader='shaded', glOptions='opaque')
        # позиция устанавливаем через transform в paint метода view; проще хранить и трансформировать при добавлении
        # Но pgl.GLMeshItem поддерживает translate/rotate via setTransform или resetTransform/translate.
        self.mesh.resetTransform()
        self.mesh.translate(float(self.pos[0]), float(self.pos[1]), float(self.pos[2]))

    def _create_label_items(self):
        """
        Создаёт QImage для текста, и пытается создать GLTextureItem (pg.opengl.GLTextureItem).
        Если он недоступен, хранит QImage — внешняя отрисовка будет использовать PyOpenGL.
        """
        self.qimg = qimage_for_text(self.label, size=14, padding=6, color=(255,255,255,255), bg=(0,0,0,0))
        # Try to wrap into pyqtgraph GLTextureItem (may work on some versions)
        try:
            self.gltex = pg.opengl.GLTextureItem(self.qimg)
            # GLTextureItem позиционируется в origin; мы не можем задать easy translate, будем рисовать manually if needed
            self.gltex.resetTransform()
        except Exception:
            self.gltex = None
            self.texture_id = None
        # If gltex not available, we will create OpenGL texture lazily when painting
        self._texture_created = False

    def add_to_view(self, view):
        """
        Добавляем sphere и (если есть) gltex в сцену.
        """
        self.view = view
        view.addItem(self.mesh)
        if self.gltex is not None:
            # place the texture roughly above sphere center
            # GLTextureItem в pyqtgraph не имеет translate API одинаково везде, но можно попробовать:
            try:
                self.gltex.translate(float(self.pos[0]), float(self.pos[1]), float(self.pos[2] + self.radius + 0.3))
                view.addItem(self.gltex)
            except Exception:
                # оставляем gltex без добавления, будем рисовать вручную в paint_label
                pass

    def remove_from_view(self, view):
        try:
            view.removeItem(self.mesh)
        except Exception:
            pass
        if getattr(self, "gltex", None) is not None:
            try:
                view.removeItem(self.gltex)
            except Exception:
                pass

    def update_label_text(self, new_text):
        self.label = new_text
        self.qimg = qimage_for_text(self.label, size=14, padding=6, color=(255,255,255,255), bg=(0,0,0,0))
        if self.gltex is not None:
            try:
                # naive recreation
                try:
                    self.view.removeItem(self.gltex)
                except Exception:
                    pass
                self.gltex = pg.opengl.GLTextureItem(self.qimg)
                self.gltex.translate(float(self.pos[0]), float(self.pos[1]), float(self.pos[2] + self.radius + 0.3))
                self.view.addItem(self.gltex)
            except Exception:
                self.gltex = None
        self._texture_created = False  # force recreate GL texture on next manual paint

    # -----------------------
    # Manual label painting (if GLTextureItem not usable)
    # -----------------------
    def _ensure_gl_texture(self):
        """
        Создаёт OpenGL texture из self.qimg и сохраняет texture_id.
        Вызывать внутри GL-контекста.
        """
        if self._texture_created:
            return
        if self.qimg is None:
            return
        # Convert QImage to bytes
        qim = self.qimg
        w = qim.width(); h = qim.height()
        ptr = qim.bits()
        ptr.setsize(qim.byteCount())
        data = ptr.asstring()
        # Создать текстуру
        tex_id = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, tex_id)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_LINEAR)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_LINEAR)
        GL.glPixelStorei(GL.GL_UNPACK_ALIGNMENT,1)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA, w, h, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, data)
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        self.texture_id = tex_id
        self.tex_w = w; self.tex_h = h
        self._texture_created = True

    def paint_label(self, camera_pos):
        """
        Рисует текстурированный квадрат так, чтобы он был ориентирован к камере.
        Требует GL-контекста активного.
        Должен быть вызвано после основного рендера сцены (или внутри сцены), но в контексте OpenGL.
        """
        # Если есть pyqtgraph GLTextureItem и он уже добавлен, оно само рендерится — можно пропустить.
        if getattr(self, "gltex", None) is not None and self.gltex is not None:
            return

        # Ensure GL texture exists
        self._ensure_gl_texture()
        if not getattr(self, "texture_id", None):
            return

        # Compute billboard orientation:
        cam = np.array(camera_pos, dtype=float)
        to_cam = cam - self.pos
        # normalize
        d = np.linalg.norm(to_cam)
        if d == 0:
            to_cam = np.array([0,0,1.0])
            d = 1.0
        to_cam /= d

        # Determine right and up vectors for quad (we choose world-up = [0,0,1])
        world_up = np.array([0.0, 0.0, 1.0])
        right = np.cross(world_up, to_cam)
        if np.linalg.norm(right) < 1e-6:
            # camera is aligned with up vector, pick arbitrary right
            right = np.array([1.0, 0.0, 0.0])
        else:
            right /= np.linalg.norm(right)
        up = np.cross(to_cam, right)
        up /= np.linalg.norm(up)

        # size of quad in world units (scale by radius)
        scale = max(0.6 * self.radius, 0.4)
        half_w = scale * (self.tex_w / max(self.tex_h,1))  # keep aspect ratio: width scaled by image ratio
        half_h = scale

        # Compute quad corner positions in world space
        center = self.pos + to_cam * (self.radius + 0.25)  # slightly in front of sphere
        p1 = center - right * half_w - up * half_h
        p2 = center + right * half_w - up * half_h
        p3 = center + right * half_w + up * half_h
        p4 = center - right * half_w + up * half_h

        # Draw textured quad using immediate mode (compatibility)
        GL.glEnable(GL.GL_TEXTURE_2D)
        GL.glBindTexture(GL.GL_TEXTURE_2D, int(self.texture_id))
        GL.glColor4f(1.0, 1.0, 1.0, 1.0)
        GL.glBegin(GL.GL_QUADS)
        GL.glTexCoord2f(0.0, 1.0); GL.glVertex3f(*p1)
        GL.glTexCoord2f(1.0, 1.0); GL.glVertex3f(*p2)
        GL.glTexCoord2f(1.0, 0.0); GL.glVertex3f(*p3)
        GL.glTexCoord2f(0.0, 0.0); GL.glVertex3f(*p4)
        GL.glEnd()
        GL.glBindTexture(GL.GL_TEXTURE_2D, 0)
        GL.glDisable(GL.GL_TEXTURE_2D)
