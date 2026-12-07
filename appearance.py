from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter
from PySide6.QtWidgets import (
    QButtonGroup, QComboBox, QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout,
    QLabel, QListWidget, QPushButton, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from themes import ACCENTS, MODES, THEMES, theme_colors


class ThemePreview(QWidget):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(360, 178)
        self.colors = theme_colors("Graphit", "standard")

    def paintEvent(self, event):
        colors = self.colors
        width, height = self.width(), self.height()
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors["tab_strip"]))
            painter.drawRoundedRect(QRectF(1, 1, width - 2, height - 2), 14, 14)
            painter.setBrush(QColor(colors["toolbar_top"]))
            painter.drawRoundedRect(QRectF(14, 12, 118, 27), 8, 8)
            painter.drawRect(QRectF(1, 31, width - 2, 34))
            address = QColor(colors["address"])
            painter.setBrush(address if address.isValid() else QColor(colors["toolbar_bottom"]))
            painter.drawRoundedRect(QRectF(14, 39, width - 28, 17), 8, 8)
            gradient = QLinearGradient(0, 64, width, height)
            gradient.setColorAt(0, QColor(colors["toolbar_bottom"]))
            gradient.setColorAt(1, QColor(colors["tab_strip"]))
            painter.setBrush(gradient)
            painter.drawRoundedRect(QRectF(8, 64, width - 16, height - 72), 10, 10)
            painter.setPen(QColor(colors["accent"]))
            painter.setBrush(QColor(colors["toolbar_top"]))
            painter.drawRoundedRect(QRectF(width * 0.21, height * 0.62, width * 0.58, 24), 12, 12)


class BrowserSettings(QDialog):
    def __init__(self, theme, accent, mode, parent):
        super().__init__(parent)
        self.setPalette(parent.palette())
        self.setObjectName("browserSettings")
        self.setWindowTitle("Browser-Einstellungen")
        self.resize(690, 445)
        self.accent = accent
        outer = QVBoxLayout(self)
        body = QHBoxLayout()
        outer.addLayout(body, 1)
        categories = QListWidget()
        categories.setObjectName("settingsCategories")
        categories.setFixedWidth(148)
        categories.addItems(["Darstellung", "Workspaces", "Tastenkürzel", "Datenschutz"])
        body.addWidget(categories)
        pages = QStackedWidget()
        body.addWidget(pages, 1)
        appearance = QWidget()
        controls = QVBoxLayout(appearance)
        heading = QLabel("Darstellung")
        heading.setObjectName("settingsTitle")
        controls.addWidget(heading)
        options = QHBoxLayout()
        options.addWidget(QLabel("Design"))
        self.theme = QComboBox()
        self.theme.addItems(THEMES.keys())
        self.theme.setCurrentText(theme)
        options.addWidget(self.theme, 1)
        self.mode = QComboBox()
        self.mode.setAccessibleName("Hell- oder Dunkelmodus")
        for key, name in MODES.items():
            self.mode.addItem(name, key)
        self.mode.setCurrentIndex(self.mode.findData(mode))
        options.addWidget(self.mode)
        reset = QPushButton("Standard")
        options.addWidget(reset)
        controls.addLayout(options)
        controls.addWidget(QLabel("Farbton"))
        grid = QGridLayout()
        grid.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.swatches = QButtonGroup(self)
        for index, (key, (name, value)) in enumerate(ACCENTS.items()):
            button = QToolButton()
            button.setFixedSize(QSize(33, 33))
            button.setCheckable(True)
            button.setAccessibleName(name)
            button.setToolTip(name)
            button.setProperty("accent", key)
            color = value or "#8299de"
            button.setStyleSheet(
                f"QToolButton {{ border-radius: 16px; border: 2px solid #444d61; "
                f"background: qlineargradient(x1:0,y1:0,x2:0,y2:1, "
                f"stop:0 #242b3a, stop:0.49 #242b3a, stop:0.50 {color}, stop:1 {color}); }}"
                "QToolButton:checked, QToolButton:focus { border-color: #ffffff; }"
            )
            self.swatches.addButton(button)
            button.setChecked(key == accent)
            grid.addWidget(button, 0, index)
        controls.addLayout(grid)
        controls.addWidget(QLabel("Vorschau"))
        self.preview = ThemePreview()
        controls.addWidget(self.preview, 1)
        pages.addWidget(appearance)
        for _ in range(3):
            page = QLabel("Dieser Bereich kommt später.")
            page.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pages.addWidget(page)
        categories.currentRowChanged.connect(pages.setCurrentIndex)
        categories.setCurrentRow(0)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Übernehmen")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.theme.currentTextChanged.connect(self.update_preview)
        self.mode.currentIndexChanged.connect(self.update_preview)
        self.swatches.buttonClicked.connect(self.select_accent)
        reset.clicked.connect(self.reset)
        self.update_preview()

    def select_accent(self, button):
        self.accent = button.property("accent")
        self.update_preview()

    def reset(self):
        self.theme.setCurrentText("Graphit")
        self.mode.setCurrentIndex(self.mode.findData("dark"))
        self.swatches.buttons()[0].click()

    def update_preview(self):
        self.preview.colors = theme_colors(self.theme.currentText(), self.accent, self.mode.currentData())
        self.preview.update()
