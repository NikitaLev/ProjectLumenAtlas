# Простейшая фабрика линий для рёбер (GLLinePlotItem)

import pyqtgraph.opengl as pgl
import numpy as np
from gl.util import qimage_from_path

def mk_edge_line(p1, p2, color=(0.8,0.8,0.2,1.0), width=1.0):
    pts = np.array([p1, p2], dtype=float)
    line = pgl.GLLinePlotItem(pos=pts, color=color, width=width, antialias=True)
    return line
