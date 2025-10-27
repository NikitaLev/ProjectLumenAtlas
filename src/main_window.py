# Основное окно приложения: связывает storage, UI и 3D-сцену

from PyQt6 import QtWidgets, QtCore
from PyQt6.QtCore import QTimer
import pyqtgraph.opengl as pgl
from storage import Storage
from models import Node
from ui.editors import EditorDialog
from ui.inspectors import InspectorWidget
from gl.billboard import SphereNode
from gl.edges import mk_edge_line
import numpy as np

class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("LumenAtlas — 3D Idea Graph")
        self.resize(1200, 800)

        self.storage = Storage()

        central = QtWidgets.QWidget()
        self.setCentralWidget(central)
        h = QtWidgets.QHBoxLayout(central)

        # Left: controls and list
        left = QtWidgets.QWidget()
        left_v = QtWidgets.QVBoxLayout(left)
        btn_new = QtWidgets.QPushButton("New node")
        btn_new.clicked.connect(self.create_node_ui)
        left_v.addWidget(btn_new)
        self.node_list = QtWidgets.QListWidget()
        self.node_list.itemClicked.connect(self.on_node_list_clicked)
        left_v.addWidget(self.node_list)
        h.addWidget(left, 1)

        # Center: 3D view
        self.view = pgl.GLViewWidget()
        self.view.opts['distance'] = 20
        h.addWidget(self.view, 3)

        #сетка
        #grid = pgl.GLGridItem() 
        #grid.scale(2,2,1)
        #self.view.addItem(grid)

        # Right: inspector
        right = QtWidgets.QWidget()
        right_v = QtWidgets.QVBoxLayout(right)
        self.inspector = InspectorWidget(self.storage, parent=self)
        right_v.addWidget(self.inspector)
        h.addWidget(right, 1)

        # Internal
        self.node_items = {}
        self.edge_items = {}
        self.selected_node_id = None

        self._load_all()
        self._setup_interaction()
        self._label_timer = QTimer(self)
        self._label_timer.timeout.connect(self._update_billboards)
        self._label_timer.start(30) 

    def _update_billboards(self):
        # cameraPosition возвращает позицию камеры (tuple)
        cam = self.view.cameraPosition()
        # важно: отрисовка OpenGL контекста уже активна при paintGL, но вызов из таймера выполняется в основном потоке.
        # Мы будем просить каждый билборд отрисовать свою текстуру через OpenGL immediate mode.
        # Однако функция должна вызываться в контексте, где GL контекст доступен. pyqtgraph гарантирует корректный контекст
        # во время paintGL, но таймер может вызывать тогда, когда контекст не активен. Поэтому используем update() сцены:
        # mark the view to update (repaint), и при paintGL вызвать paint_label. Упростим: вызываем view.update()
        # а в paint cycle pyqtgraph'а (в drawItemTree) наши BillboardMesh.paint должны вызывать paint_label.
        # Для простоты: тут только обновляем texture creation state and call view.update()
        for nid, item in self.node_items.items():
            # если item — SphereNode wrapper, вызовем item.paint_label позже; если используете BillboardMesh, адаптируйте
            if hasattr(item, "paint_label"):
                # ensure textures exist by creating them in GL context; we'll just request repaint
                pass
        self.view.update()

    def _load_all(self):
        # clear scene
        for item in list(self.node_items.values()):
            try:
                self.view.removeItem(item)
            except Exception:
                pass
        for item in list(self.edge_items.values()):
            try:
                self.view.removeItem(item)
            except Exception:
                pass
        self.node_items.clear()
        self.edge_items.clear()
        self.node_list.clear()

        nodes = self.storage.all_nodes()
        for n in nodes:
            self._add_node_visual(n)
            self.node_list.addItem(f"{n.title} [{n.id[:6]}]")

        edges = self.storage.all_edges()
        for e in edges:
            self._add_edge_visual(e)

        self.inspector._refresh_targets()

    def _add_node_visual(self, node: Node):
        # создаём обёртку SphereNode
        sphere = SphereNode((node.x, node.y, node.z), radius=0.9, label=node.title)
        sphere.node_id = node.id
        sphere.source_node = node

        # добавляем в сцену только GL-объекты, которые ожидает pyqtgraph
        try:
            self.view.addItem(sphere.mesh)      # GLMeshItem
        except Exception:
            pass
        if getattr(sphere, "gltex", None) is not None:
            try:
                self.view.addItem(sphere.gltex)
            except Exception:
                pass

        # сохраняем обёртку для логики, обновлений и метаданных
        self.node_items[node.id] = sphere



    def _add_edge_visual(self, edge):
        src = self.storage.get_node(edge.source)
        tgt = self.storage.get_node(edge.target)
        if not src or not tgt:
            return
        line = mk_edge_line((src.x, src.y, src.z), (tgt.x, tgt.y, tgt.z))
        line.edge_id = edge.id
        try:
            self.view.addItem(line)
        except Exception:
            pass
        self.edge_items[edge.id] = line

    def _setup_interaction(self):
        self.view.mousePressEvent = self._view_mouse_press

    def _view_mouse_press(self, ev):
        if ev.button() == QtCore.Qt.MouseButton.LeftButton:
            # approximate pick: choose closest by screen-metric using camera position
            cam = self.view.cameraPosition()
            candidates = []
            for nid, item in self.node_items.items():
                pos = item.pos
                v = pos - np.array(cam)
                d = np.linalg.norm(v)
                screen_metric = np.hypot(v[0], v[1]) / max(d, 1e-6)
                candidates.append((screen_metric, d, nid))
            if candidates:
                candidates.sort(key=lambda t: (t[0], t[1]))
                chosen = candidates[0][2]
                self.select_node(chosen)
        super(pgl.GLViewWidget, self.view).mousePressEvent(ev)

    def select_node(self, node_id):
        self.selected_node_id = node_id
        node = self.storage.get_node(node_id)
        if not node:
            return
        self.inspector.set_selected(node_id)

        # простая визуальная подсветка: масштабируем выбранную сферу
        for nid, sphere in self.node_items.items():
            # sphere может быть либо оболочкой (SphereNode), либо непосредственным GLItem — обработаем оба варианта
            gl_item = None
            if hasattr(sphere, "mesh"):
                gl_item = sphere.mesh
            elif hasattr(sphere, "_glmesh"):
                gl_item = sphere._glmesh
            else:
                # возможно в старой версии вы сохраняли прямой GL-объект
                gl_item = sphere

            try:
                gl_item.resetTransform()
            except Exception:
                pass

        # увеличим выбранный
        selected = self.node_items.get(node_id)
        if selected is not None:
            if hasattr(selected, "mesh"):
                target = selected.mesh
            elif hasattr(selected, "_glmesh"):
                target = selected._glmesh
            else:
                target = selected
            try:
                target.resetTransform()
                target.scale(1.2, 1.2, 1.2)
            except Exception:
                pass


    # UI actions
    def create_node_ui(self):
        pos = np.random.normal(scale=3.0, size=(3,))
        node = Node.new(x=float(pos[0]), y=float(pos[1]), z=float(pos[2]))
        dlg = EditorDialog(node, parent=self)
        if dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            res = dlg.get_result()
            node.title = res["title"] or node.title
            node.body = res["body"]
            node.image_path = res["image_path"] or None
            node.tags = res["tags"] or ""
            self.storage.add_node(node)
            self._load_all()

    def edit_selected_node(self):
        if not self.selected_node_id:
            QtWidgets.QMessageBox.information(self, "No selection", "Select a node first")
            return
        node = self.storage.get_node(self.selected_node_id)
        dlg = EditorDialog(node, parent=self)
        if dlg.exec() == QtWidgets.QDialog.DialogCode.Accepted:
            res = dlg.get_result()
            node.title = res["title"] or node.title
            node.body = res["body"]
            node.image_path = res["image_path"] or None
            node.tags = res["tags"] or ""
            node.updated_at = node.updated_at  # timestamp could be set here
            self.storage.update_node(node)
            self._load_all()

    def delete_selected_node(self):
        if not self.selected_node_id:
            QtWidgets.QMessageBox.information(self, "No selection", "Select a node first")
            return
        confirm = QtWidgets.QMessageBox.question(self, "Delete", "Delete selected node and its edges?")
        if confirm == QtWidgets.QMessageBox.StandardButton.Yes:
            self.storage.delete_node(self.selected_node_id)
            self.selected_node_id = None
            self._load_all()

    def create_edge_from_selected(self):
        if not self.selected_node_id:
            QtWidgets.QMessageBox.information(self, "No source", "Select source node first")
            return
        target = self.inspector.edge_target_combo.currentData()
        if not target:
            QtWidgets.QMessageBox.information(self, "No target", "Choose a target node")
            return
        label = self.inspector.edge_label_edit.text().strip()
        from models import Edge
        e = Edge.new(self.selected_node_id, target, label=label)
        self.storage.add_edge(e)
        self._load_all()

    def on_node_list_clicked(self, item):
        text = item.text()
        if "[" in text and "]" in text:
            short = text.split("[")[-1].strip("]")
            for n in self.storage.all_nodes():
                if n.id.startswith(short):
                    self.select_node(n.id)
                    break
