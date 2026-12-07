from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QCursor, QPainter, QPixmap
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QLineEdit, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)
from PySide6.QtWebEngineWidgets import QWebEngineView


SEARCH_ICON_SIZE = QSize(24, 24)


class StartPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("tabHome")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.background = QPixmap()

    def set_background(self, background):
        self.background = background
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.background.isNull() or self.size().isEmpty():
            return
        image_size = self.background.size()
        crop = self.size().scaled(image_size, Qt.AspectRatioMode.KeepAspectRatio)
        source = QRect((image_size.width() - crop.width()) // 2,
                       (image_size.height() - crop.height()) // 2,
                       crop.width(), crop.height())
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            painter.drawPixmap(self.rect(), self.background, source)


class BrowserTab(QStackedWidget):
    def __init__(self, search_icon, background_icon, background_menu, navigate, parent=None):
        super().__init__(parent)
        self.home = StartPage()
        self.pinned = False
        self.thumbnail = QPixmap()
        self.search = QLineEdit()
        self.search.setObjectName("homeSearch")
        self.search.setAccessibleName("Websuche auf der Startseite")
        self.search.setPlaceholderText("Im Web suchen oder Adresse eingeben")
        self.search.setMaximumWidth(620)
        self.search.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.search.setTextMargins(0, 0, 42, 0)
        self.search.returnPressed.connect(lambda: navigate(self.search.text()))

        self.search_button = QToolButton(self.search)
        self.search_button.setObjectName("homeSearchButton")
        self.search_button.setIcon(search_icon)
        self.search_button.setIconSize(SEARCH_ICON_SIZE)
        self.search_button.setFixedSize(38, 38)
        self.search_button.setAccessibleName("Im Web suchen")
        self.search_button.setToolTip("Im Web suchen")
        self.search_button.clicked.connect(self.search.returnPressed)
        button_layout = QHBoxLayout(self.search)
        button_layout.setContentsMargins(0, 0, 12, 0)
        button_layout.addStretch()
        button_layout.addWidget(self.search_button, alignment=Qt.AlignmentFlag.AlignVCenter)

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self.search, 30)
        row.addStretch()
        layout = QVBoxLayout()
        layout.addStretch()
        layout.addLayout(row)
        self.workspace_home = QWidget()
        self.workspace_home.setMaximumWidth(620)
        self.workspace_home.setObjectName("workspaceHome")
        workspace_layout = QVBoxLayout(self.workspace_home)
        workspace_layout.setContentsMargins(0, 10, 0, 0)
        self.workspace_links = QHBoxLayout()
        self.workspace_links.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        workspace_layout.addLayout(self.workspace_links)
        layout.addWidget(self.workspace_home, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.workspace_home.hide()
        layout.addStretch()

        self.background_button = QToolButton(self.home)
        self.background_button.setObjectName("backgroundButton")
        self.background_button.setIcon(background_icon)
        self.background_button.setIconSize(QSize(20, 20))
        self.background_button.setFixedSize(40, 40)
        self.background_button.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.background_button.setAccessibleName("Startseitenhintergrund ändern")
        self.background_button.setToolTip("Startseitenhintergrund ändern")
        self.background_button.clicked.connect(lambda: self.show_background_menu(background_menu))
        home_layout = QGridLayout(self.home)
        home_layout.setContentsMargins(24, 16, 24, 16)
        home_layout.addLayout(layout, 0, 0)
        home_layout.addWidget(
            self.background_button, 0, 0,
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignRight,
        )

        self.view = QWebEngineView()
        self.addWidget(self.home)
        self.addWidget(self.view)
        self.view.loadStarted.connect(lambda: self.setCurrentWidget(self.view))

    def set_workspace_home(self, links, open_url):
        while self.workspace_links.count():
            item = self.workspace_links.takeAt(0)
            item.widget().deleteLater()
        for link in links[:3]:
            button = QToolButton()
            button.setText(button.fontMetrics().elidedText(link["title"], Qt.TextElideMode.ElideRight, 130))
            button.setToolTip(link["title"])
            button.clicked.connect(lambda checked=False, url=link["url"]: open_url(QUrl(url), self))
            self.workspace_links.addWidget(button)
        self.workspace_home.setVisible(bool(links))

    def capture_thumbnail(self):
        if self.isVisible() and self.width() > 0 and self.height() > 0:
            self.thumbnail = self.grab().scaled(
                QSize(440, 248),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )

    def show_background_menu(self, menu):
        button = self.background_button
        x = button.width() - menu.sizeHint().width()
        menu.aboutToHide.connect(
            lambda: QTimer.singleShot(0, self, self.refresh_background_hover),
            Qt.ConnectionType.SingleShotConnection,
        )
        menu.popup(button.mapToGlobal(QPoint(x, button.height() + 4)))

    def refresh_background_hover(self):
        button = self.background_button
        inside = button.rect().contains(button.mapFromGlobal(QCursor.pos()))
        button.setAttribute(Qt.WidgetAttribute.WA_UnderMouse, inside)
        button.update()

    def focus_content(self):
        target = self.view if self.currentWidget() is self.view else self.search
        target.setFocus()
