from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QHBoxLayout, QTabBar, QToolButton, QWidget


CLOSE_ICON_SIZE = QSize(18, 18)
FAVICON_SIZE = QSize(16, 16)
ADD_ICON_SIZE = QSize(21, 21)
TAB_HEIGHT = 38
PREFERRED_TAB_WIDTH = 208
LABEL_TRAILING_SPACE = 40
PAIR_TRAILING_SPACE = 30


class TabLabel(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.resize(0, 24)
        self.title = "Neuer Tab"
        self.favicon = QIcon()
        self.fallback = QIcon()
        self.pinned = False
        self.right_title = ""
        self.right_favicon = QIcon()
        self.section_close_icon = QIcon()

    def left_close_rect(self):
        return QRect(self.section_boundary() - 17, (self.height() - 14) // 2, 14, 14)

    def section_boundary(self):
        trailing = PAIR_TRAILING_SPACE if self.right_title else LABEL_TRAILING_SPACE
        return (self.width() + trailing) // 2 - 2

    def paintEvent(self, event):
        with QPainter(self) as painter:
            if self.pinned:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(self.parentWidget().pin_color)
                painter.drawEllipse(QRect(3, self.height() // 2 - 2, 4, 4))
            if self.right_title:
                middle = self.section_boundary()
                self.paint_segment(painter, 0, self.left_close_rect().left() - 1, self.title, self.favicon)
                self.section_close_icon.paint(painter, self.left_close_rect())
                divider = QColor(self.parentWidget().label_color)
                divider.setAlpha(57)
                painter.setPen(divider)
                painter.drawLine(middle, 4, middle, self.height() - 4)
                self.paint_segment(painter, middle, self.width(), self.right_title, self.right_favicon)
            else:
                self.paint_segment(painter, 0, self.width(), self.title, self.favicon)

    def paint_segment(self, painter, left, right, title, icon):
        icon = self.fallback if icon.isNull() else icon
        icon_size = 14 if self.right_title else 16
        inset = 5 if self.right_title else 10
        icon.paint(painter, QRect(left + inset, (self.height() - icon_size) // 2, icon_size, icon_size))
        font = self.parentWidget().font()
        if self.right_title:
            font.setPixelSize(13)
        painter.setFont(font)
        color = self.parentWidget().label_color
        painter.setPen(color)
        start = left + inset + icon_size + (6 if self.right_title else 8)
        text = QRect(start, 0, max(0, right - start), self.height())
        if text.isEmpty():
            return
        metrics = painter.fontMetrics()
        if self.right_title and metrics.horizontalAdvance(title) > text.width():
            end = text.right() + 1
            fade = QLinearGradient(max(start, end - 9), 0, end, 0)
            fade.setColorAt(0, color)
            transparent = QColor(color)
            transparent.setAlpha(0)
            fade.setColorAt(1, transparent)
            painter.save()
            painter.setClipRect(text)
            painter.setPen(QPen(QBrush(fade), 1))
            baseline = (self.height() - metrics.height()) // 2 + metrics.ascent()
            painter.drawText(start, baseline, title)
            painter.restore()
        else:
            title = metrics.elidedText(title, Qt.TextElideMode.ElideRight, text.width())
            painter.drawText(text, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)


class BrowserTabBar(QTabBar):
    splitCloseRequested = Signal(int)
    splitSideClicked = Signal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDrawBase(False)
        self.folder_color = QColor()
        self.label_color = QColor("#f0f2f7")
        self.pin_color = QColor("#9db2f2")
        self.pair_label = None
        self.close_press = None

    def set_theme_colors(self, colors):
        self.folder_color = QColor(colors["toolbar_top"])
        self.label_color = QColor(colors["foreground"])
        self.pin_color = QColor(colors["accent"])
        for label in self.findChildren(TabLabel):
            label.update()
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.currentIndex() < 0 or not self.folder_color.isValid():
            return

        rect = self.tabRect(self.currentIndex())
        left, right = rect.left(), rect.right() + 1
        top, bottom = rect.top() + 3, rect.bottom() + 1
        shoulder, corner = 7, 9

        # The outward curves meet the address bar without a border across the base.
        path = QPainterPath()
        path.moveTo(left, bottom)
        path.quadTo(left + shoulder, bottom, left + shoulder, bottom - shoulder)
        path.lineTo(left + shoulder, top + corner)
        path.quadTo(left + shoulder, top, left + shoulder + corner, top)
        path.lineTo(right - shoulder - corner, top)
        path.quadTo(right - shoulder, top, right - shoulder, top + corner)
        path.lineTo(right - shoulder, bottom - shoulder)
        path.quadTo(right - shoulder, bottom, right, bottom)
        path.closeSubpath()

        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.fillPath(path, self.folder_color)

    def tabSizeHint(self, index):
        available = self.width() // max(self.count(), 1)
        width = max(96, min(PREFERRED_TAB_WIDTH, available))
        return QSize(width, TAB_HEIGHT)

    def mousePressEvent(self, event):
        point = event.position().toPoint()
        index = self.tabAt(point)
        label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
        if event.button() == Qt.MouseButton.LeftButton and label is not None and label is self.pair_label:
            local = label.mapFrom(self, point)
            if label.left_close_rect().adjusted(-3, -3, 3, 3).contains(local):
                self.close_press = label
                event.accept()
                return
            super().mousePressEvent(event)
            self.splitSideClicked.emit(local.x() >= label.section_boundary())
            return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if self.close_press is not None and event.button() == Qt.MouseButton.LeftButton:
            label, self.close_press = self.close_press, None
            point = event.position().toPoint()
            index = self.tabAt(point)
            if self.tabButton(index, QTabBar.ButtonPosition.LeftSide) is label:
                local = label.mapFrom(self, point)
                if label.left_close_rect().adjusted(-3, -3, 3, 3).contains(local):
                    self.tabCloseRequested.emit(index)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def install_tab_controls(self, index, close_icon, fallback_icon):
        container = QWidget(self)
        container.setFixedSize(34, 24)
        button = QToolButton(container)
        button.setObjectName("tabCloseButton")
        button.setIcon(close_icon)
        button.setIconSize(CLOSE_ICON_SIZE)
        button.setFixedSize(24, 24)
        button.setToolTip("Tab schließen")
        button.setAccessibleName("Tab schließen")
        button.clicked.connect(lambda: self.request_close(container))
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)

        label = TabLabel(self)
        label.fallback = fallback_icon
        label.section_close_icon = close_icon
        self.setTabButton(index, QTabBar.ButtonPosition.LeftSide, label)
        self.setTabButton(index, QTabBar.ButtonPosition.RightSide, container)
        self.refresh_tab_labels()

    def refresh_tab_labels(self):
        for index in range(self.count()):
            label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
            if label is not None:
                trailing = PAIR_TRAILING_SPACE if label.right_title else LABEL_TRAILING_SPACE
                label.resize(max(0, self.tabRect(index).width() - trailing), 24)

    def tabLayoutChange(self):
        super().tabLayoutChange()
        self.refresh_tab_labels()

    def set_title(self, index, title):
        label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
        label.title = title
        self.update_label(index, label)

    def update_label(self, index, label):
        text = f"{label.title} · {label.right_title}" if label.right_title else label.title
        self.setTabText(index, text)
        self.setTabToolTip(index, text)
        label.update()

    def set_split_pair(self, index, title="", icon=None):
        label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
        previous, self.pair_label = self.pair_label, label
        if previous is not None and previous is not label:
            previous.right_title = ""
            for other in range(self.count()):
                if self.tabButton(other, QTabBar.ButtonPosition.LeftSide) is previous:
                    self.configure_close_button(other, paired=False)
                    self.update_label(other, previous)
                    break
        if label is not None:
            label.right_title = title
            label.right_favicon = icon if icon is not None else QIcon()
            if previous is not label:
                self.configure_close_button(index, paired=True)
            self.update_label(index, label)
        self.refresh_tab_labels()

    def configure_close_button(self, index, paired):
        container = self.tabButton(index, QTabBar.ButtonPosition.RightSide)
        container.setFixedWidth(27 if paired else 34)
        container.layout().setContentsMargins(0, 0, 0 if paired else 8, 0)
        button = container.findChild(QToolButton, "tabCloseButton")
        text = "Rechte Split-Seite schließen" if paired else "Tab schließen"
        button.setToolTip(text)
        button.setAccessibleName(text)

    def set_favicon(self, index, icon):
        label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
        label.favicon = icon
        label.update()

    def set_fallback_icon(self, icon):
        for index in range(self.count()):
            label = self.tabButton(index, QTabBar.ButtonPosition.LeftSide)
            label.fallback = icon
            label.update()

    def request_close(self, container):
        for index in range(self.count()):
            if self.tabButton(index, QTabBar.ButtonPosition.RightSide) is container:
                if self.tabButton(index, QTabBar.ButtonPosition.LeftSide) is self.pair_label:
                    self.splitCloseRequested.emit(index)
                else:
                    self.tabCloseRequested.emit(index)
                return

    def set_close_icon(self, icon):
        for index in range(self.count()):
            container = self.tabButton(index, QTabBar.ButtonPosition.RightSide)
            container.findChild(QToolButton, "tabCloseButton").setIcon(icon)
            self.tabButton(index, QTabBar.ButtonPosition.LeftSide).section_close_icon = icon


class TabStrip(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(TAB_HEIGHT)
        self.bar = BrowserTabBar(self)
        self.workspace_button = QToolButton(self)
        self.workspace_button.setObjectName("workspaceButton")
        self.workspace_button.setFixedSize(182, 30)
        self.workspace_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.workspace_button.setAccessibleName("Workspace wechseln")
        self.leave_workspace = QToolButton(self)
        self.leave_workspace.setObjectName("tabCloseButton")
        self.leave_workspace.setFixedSize(26, 26)
        self.leave_workspace.setToolTip("Workspace verlassen")
        self.leave_workspace.setAccessibleName("Workspace verlassen")
        self.leave_workspace.hide()
        self.add_button = QToolButton(self)
        self.add_button.setObjectName("tabAddButton")
        self.add_button.setFixedSize(30, 30)
        self.add_button.setIconSize(ADD_ICON_SIZE)
        self.add_button.setAccessibleName("Neuen Tab öffnen")
        self.add_button.setToolTip("Neuen Tab öffnen")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.position_controls()

    def position_controls(self):
        gap = 4
        workspace_x = max(0, self.width() - self.workspace_button.width() - gap)
        leave_width = 0 if self.leave_workspace.isHidden() else self.leave_workspace.width() + gap
        available = max(0, workspace_x - leave_width - self.add_button.width() - 3 * gap)
        width = min(self.bar.count() * PREFERRED_TAB_WIDTH, available)
        self.workspace_button.move(workspace_x, (self.height() - self.workspace_button.height()) // 2)
        self.leave_workspace.move(workspace_x - leave_width, (self.height() - self.leave_workspace.height()) // 2)
        self.bar.setGeometry(0, 0, width, self.height())
        self.add_button.move(width + 1, (self.height() - self.add_button.height()) // 2)
