import sys

from PySide6.QtWidgets import QApplication

from browser import BrowserWindow


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Browser Starter")
    window = BrowserWindow()
    window.resize(1150, 750)
    window.show()
    sys.exit(app.exec())
