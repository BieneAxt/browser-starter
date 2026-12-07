from dataclasses import dataclass

from PySide6.QtCore import QMimeData, QSize, Qt, Signal
from PySide6.QtGui import QDrag, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtWidgets import (
    QApplication, QDialog, QGridLayout, QHBoxLayout, QLabel, QScrollArea, QToolButton,
    QVBoxLayout, QWidget,
)


TAB_MIME = "application/x-browser-starter-tab"
THUMBNAIL = QSize(252, 142)


@dataclass
class TabPreview:
    workspace: str
    index: int
    title: str
    url: str
    thumbnail: QPixmap
    icon: QIcon


class PreviewCard(QToolButton):
    def __init__(self, number, tab, background):
        super().__init__()
        self.number = number
        self.drag_origin = None
        self.setObjectName("tabPreviewCard")
        self.title = tab.title
        self.setAccessibleName(tab.title)
        self.setToolTip(tab.title + (f"\n{tab.url}" if tab.url else ""))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 7, 8, 8)
        layout.setSpacing(6)
        header = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(tab.icon.pixmap(16, 16))
        self.heading = QLabel()
        self.heading.setTextFormat(Qt.TextFormat.PlainText)
        header.addWidget(icon)
        header.addWidget(self.heading, 1)
        layout.addLayout(header)
        self.picture = QLabel()
        self.picture.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.picture, 1)
        for label in (icon, self.heading, self.picture):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self.thumbnail = QPixmap(THUMBNAIL)
        self.thumbnail.fill(background)
        with QPainter(self.thumbnail) as painter:
            if tab.thumbnail.isNull():
                tab.icon.paint(painter, (THUMBNAIL.width() - 32) // 2, (THUMBNAIL.height() - 32) // 2, 32, 32)
            else:
                preview = tab.thumbnail.scaled(
                    THUMBNAIL, Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
                painter.drawPixmap((THUMBNAIL.width() - preview.width()) // 2,
                                   (THUMBNAIL.height() - preview.height()) // 2, preview)
        self.set_card_width(210)

    def set_card_width(self, width):
        image_width = width - 16
        image_height = round(image_width * 9 / 16)
        self.heading.setText(self.fontMetrics().elidedText(
            self.title, Qt.TextElideMode.ElideRight, width - 39,
        ))
        self.picture.setPixmap(self.thumbnail.scaled(
            image_width, image_height, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))
        self.setFixedSize(width, image_height + 42)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_origin = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_origin is not None and event.buttons() & Qt.MouseButton.LeftButton:
            distance = (event.position().toPoint() - self.drag_origin).manhattanLength()
            if distance >= QApplication.startDragDistance():
                self.drag_origin = None
                self.setDown(False)
                mime = QMimeData()
                mime.setData(TAB_MIME, b"tab")
                drag = QDrag(self)
                drag.setMimeData(mime)
                drag.setPixmap(self.picture.pixmap())
                drag.exec(Qt.DropAction.CopyAction)
                return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self.drag_origin = None
        super().mouseReleaseEvent(event)


class SplitDropTarget(QLabel):
    dropped = Signal(int)

    def __init__(self, text, parent):
        super().__init__(text, parent)
        self.setObjectName("tabSplitDrop")
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)

    def dragEnterEvent(self, event):
        if isinstance(event.source(), PreviewCard) and event.mimeData().hasFormat(TAB_MIME):
            event.acceptProposedAction()

    def dropEvent(self, event):
        card = event.source()
        if isinstance(card, PreviewCard) and event.mimeData().hasFormat(TAB_MIME):
            event.acceptProposedAction()
            self.dropped.emit(card.number)


class TabPreviewGrid(QWidget):
    chosen = Signal(int, bool)

    def __init__(self, sections, *, split_only=False, parent=None):
        super().__init__(parent)
        self.setObjectName("tabOverviewPanel")
        layout = QVBoxLayout(self)
        target = SplitDropTarget(
            "Offene Tabs · Anklicken oder hierher ziehen" if split_only else "Tab für Split View hierher ziehen",
            self,
        )
        if split_only:
            target.setObjectName("splitTabDrop")
        target.dropped.connect(lambda number: self.chosen.emit(number, True))
        layout.addWidget(target)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setObjectName("tabOverviewScroll")
        content = QWidget()
        content.setObjectName("tabOverviewContent")
        groups = QVBoxLayout(content)
        self.grids = []
        self.grid_size = None
        number = 0
        for name, tabs in sections:
            if len(sections) > 1:
                groups.addWidget(QLabel(name))
            grid = QGridLayout()
            grid.setAlignment(Qt.AlignmentFlag.AlignLeft)
            cards = []
            for tab in tabs:
                card = PreviewCard(number, tab, self.palette().color(QPalette.ColorRole.Base))
                card.clicked.connect(lambda checked=False, n=number: self.chosen.emit(n, split_only))
                cards.append(card)
                number += 1
            self.grids.append((grid, cards))
            groups.addLayout(grid)
        groups.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll, 1)
        self.reflow()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow()

    def reflow(self):
        available = self.width() - 50
        columns = max(1, min(3, available // 206))
        width = min(268, max(180, (available - (columns - 1) * 8) // columns))
        if (columns, width) == self.grid_size:
            return
        self.grid_size = (columns, width)
        for grid, cards in self.grids:
            for index, card in enumerate(cards):
                grid.removeWidget(card)
                card.set_card_width(width)
                grid.addWidget(card, index // columns, index % columns)


class TabOverview(QDialog):
    chosen = Signal(int, bool)

    def __init__(self, sections, parent):
        super().__init__(parent)
        self.setPalette(parent.palette())
        self.setObjectName("tabOverview")
        self.setWindowTitle("Tab-Übersicht")
        self.resize(725, 475)
        layout = QVBoxLayout(self)
        grid = TabPreviewGrid(sections, parent=self)
        grid.chosen.connect(self.choose)
        layout.addWidget(grid)

    def choose(self, number, split):
        self.accept()
        self.chosen.emit(number, split)
