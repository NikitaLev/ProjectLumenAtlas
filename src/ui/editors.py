# Диалог редактирования Node

from PyQt6 import QtWidgets
from models import Node

class EditorDialog(QtWidgets.QDialog):
    def __init__(self, node: Node = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Node editor")
        self.resize(600, 420)
        self.node = node

        layout = QtWidgets.QVBoxLayout(self)

        form = QtWidgets.QFormLayout()
        self.title_edit = QtWidgets.QLineEdit(node.title if node else "")
        form.addRow("Title", self.title_edit)

        self.tags_edit = QtWidgets.QLineEdit(node.tags if node else "")
        form.addRow("Tags", self.tags_edit)

        self.body_edit = QtWidgets.QPlainTextEdit(node.body if node else "")
        form.addRow("Body (Markdown)", self.body_edit)

        h = QtWidgets.QHBoxLayout()
        self.image_path_label = QtWidgets.QLineEdit(node.image_path if node and node.image_path else "")
        btn_browse = QtWidgets.QPushButton("Choose image")
        btn_browse.clicked.connect(self._choose_image)
        h.addWidget(self.image_path_label)
        h.addWidget(btn_browse)
        form.addRow("Image", h)

        layout.addLayout(form)

        buttons = QtWidgets.QDialogButtonBox()
        buttons.setStandardButtons(QtWidgets.QDialogButtonBox.StandardButton.Save | QtWidgets.QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _choose_image(self):
        fname, _ = QtWidgets.QFileDialog.getOpenFileName(self, "Choose image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if fname:
            self.image_path_label.setText(fname)

    def get_result(self):
        return {
            "title": self.title_edit.text(),
            "body": self.body_edit.toPlainText(),
            "image_path": self.image_path_label.text(),
            "tags": self.tags_edit.text()
        }
