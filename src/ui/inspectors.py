# Виджет-инспектор для выбранной ноды и управления ребрами

from PyQt6 import QtWidgets, QtCore
from models import Node, Edge

class InspectorWidget(QtWidgets.QWidget):
    def __init__(self, storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.selected_node_id = None
        self._build_ui()

    def _build_ui(self):
        v = QtWidgets.QVBoxLayout(self)
        self.title_label = QtWidgets.QLabel("Select node")
        v.addWidget(self.title_label)
        self.body_view = QtWidgets.QTextEdit()
        self.body_view.setReadOnly(True)
        v.addWidget(self.body_view)
        btn_edit = QtWidgets.QPushButton("Edit selected")
        btn_edit.clicked.connect(self.on_edit)
        v.addWidget(btn_edit)
        btn_delete = QtWidgets.QPushButton("Delete selected")
        btn_delete.clicked.connect(self.on_delete)
        v.addWidget(btn_delete)

        v.addWidget(QtWidgets.QLabel("Create edge from selected to:"))
        self.edge_target_combo = QtWidgets.QComboBox()
        v.addWidget(self.edge_target_combo)
        self.edge_label_edit = QtWidgets.QLineEdit()
        v.addWidget(self.edge_label_edit)
        btn_edge = QtWidgets.QPushButton("Create edge")
        btn_edge.clicked.connect(self.on_create_edge)
        v.addWidget(btn_edge)
        v.addStretch()

    def set_selected(self, node_id: str):
        self.selected_node_id = node_id
        node = self.storage.get_node(node_id)
        if not node:
            self.title_label.setText("Select node")
            self.body_view.setPlainText("")
            return
        self.title_label.setText(f"{node.title} [{node.id[:6]}]")
        self.body_view.setPlainText(node.body)
        self._refresh_targets()

    def _refresh_targets(self):
        self.edge_target_combo.clear()
        for n in self.storage.all_nodes():
            self.edge_target_combo.addItem(f"{n.title} ({n.id[:6]})", userData=n.id)

    def on_edit(self):
        # signal handled in MainWindow; placeholder to be connected externally
        self.parent().edit_selected_node()

    def on_delete(self):
        self.parent().delete_selected_node()

    def on_create_edge(self):
        if not self.selected_node_id:
            QtWidgets.QMessageBox.information(self, "No source", "Select source node first")
            return
        target = self.edge_target_combo.currentData()
        label = self.edge_label_edit.text().strip()
        from models import Edge
        e = Edge.new(self.selected_node_id, target, label=label)
        self.storage.add_edge(e)
        # notify parent to refresh visuals
        self.parent()._load_all()
