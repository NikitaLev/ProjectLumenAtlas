#!/usr/bin/env python3
# Точка входа приложения

from PyQt6 import QtWidgets
import sys
from main_window import MainWindow

def main():
    app = QtWidgets.QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
