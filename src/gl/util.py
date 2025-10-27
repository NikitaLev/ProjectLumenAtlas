# Вспомогательные функции для работы с QImage и конвертацией

from PyQt6 import QtGui
import os

def qimage_from_path(path: str):
    if not path or not os.path.exists(path):
        return None
    img = QtGui.QImage(path)
    if img.isNull():
        return None
    # Ensure format RGBA8888 where possible
    if img.format() != QtGui.QImage.Format.Format_RGBA8888:
        img = img.convertToFormat(QtGui.QImage.Format.Format_RGBA8888)
    return img
