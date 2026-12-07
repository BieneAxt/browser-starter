from pathlib import Path

from PySide6.QtCore import QPoint, QSettings, QSize, Qt, QUrl, QUrlQuery
from PySide6.QtGui import (
    QActionGroup, QColor, QIcon, QImageReader, QKeySequence, QPainter, QPalette, QPixmap, QShortcut,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWebEngineCore import QWebEngineNewWindowRequest
from PySide6.QtWidgets import (
    QApplication, QColorDialog, QDialog, QFileDialog, QHBoxLayout, QLineEdit, QMainWindow, QMenu,
    QMessageBox, QSizePolicy, QSplitter, QStackedWidget, QTabBar, QToolBar, QToolButton, QVBoxLayout, QWidget,
)

from address_suggestions import AddressSuggestions
from appearance import BrowserSettings
from browser_tab import SEARCH_ICON_SIZE, BrowserTab
from features import install_features
from tab_bar import ADD_ICON_SIZE, CLOSE_ICON_SIZE, FAVICON_SIZE, TabStrip
from themes import ACCENTS, CHROME_STYLE, MODES, THEMES, theme_colors
from workspaces import WorkspaceController, web_url


ICON_DIR = Path(__file__).parent / "assets" / "icons"


class BrowserWindow(QMainWindow):
    def __init__(self, settings=None):
        super().__init__()
        self.setWindowTitle("Browser Starter")
        self.settings = settings if settings is not None else QSettings("Browser Starter", "Browser Starter")
        self.focus_mode = False
        self.right_navigation = False
        self.color_mode = self.settings.value("appearance/mode", "dark", str)
        if self.color_mode not in MODES:
            self.color_mode = "dark"
        self.theme_accent = self.settings.value("appearance/accent", "standard", str)
        if self.theme_accent not in ACCENTS:
            self.theme_accent = "standard"
        self.icon_color = QColor(self.settings.value("appearance/iconColor", "#ffffff", str))
        if not self.icon_color.isValid():
            self.icon_color = QColor("#ffffff")
        chrome = QWidget()
        chrome.setObjectName("browserChrome")
        layout = QVBoxLayout(chrome)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(chrome)

        self.tab_strip = TabStrip()
        self.tab_bar = self.tab_strip.bar
        self.tab_bar.setAccessibleName("Offene Tabs")
        self.tab_bar.setMovable(True)
        self.tab_bar.setExpanding(False)
        self.tab_bar.setUsesScrollButtons(True)
        layout.addWidget(self.tab_strip)
        self.toolbar = QToolBar("Navigation")
        layout.addWidget(self.toolbar)
        self.pages = QStackedWidget()
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(9)
        splitter.addWidget(self.pages)
        layout.addWidget(splitter, 1)
        self.toolbar.setMovable(False)
        self.toolbar.setFloatable(False)
        self.toolbar.setIconSize(QSize(18, 18))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        self.back_action = self.add_toolbar_action("back", "Zurück", lambda: self.navigate_history(back=True))
        self.forward_action = self.add_toolbar_action("forward", "Vor", lambda: self.navigate_history(back=False))
        self.reload_action = self.add_toolbar_action("reload", "Seite neu laden", lambda: self.navigation_view().reload())
        address_group = QWidget()
        address_group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.address_layout = QHBoxLayout(address_group)
        self.address_layout.setContentsMargins(0, 0, 0, 0)
        self.address_layout.setSpacing(3)
        self.address_field = QWidget()
        self.address_field.setObjectName("addressField")
        self.address_field.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        field_layout = QHBoxLayout(self.address_field)
        field_layout.setContentsMargins(3, 0, 7, 0)
        field_layout.setSpacing(3)
        self.address = QLineEdit()
        self.address.setObjectName("browserAddress")
        self.address.setPlaceholderText("Adresse eingeben oder suchen")
        self.address.setAccessibleName("Adress- und Suchleiste")
        self.address.setToolTip("Webadresse eingeben oder im Web suchen")
        self.address.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.address.returnPressed.connect(self.navigate)
        field_layout.addWidget(self.address, 1)
        self.other_address = QToolButton()
        self.other_address.setObjectName("otherAddress")
        self.other_address.setMaximumWidth(195)
        self.other_address.clicked.connect(self.switch_address_side)
        self.other_address.hide()
        field_layout.addWidget(self.other_address)
        self.address_layout.addWidget(self.address_field, 1)
        self.toolbar.addWidget(address_group)
        self.update_add_tab_icon()
        self.tab_strip.add_button.clicked.connect(self.add_tab)

        self.tab_bar.currentChanged.connect(self.select_tab)
        self.tab_bar.tabCloseRequested.connect(self.close_tab)
        QShortcut(QKeySequence("Ctrl+L"), self, self.show_address)
        QShortcut(QKeySequence("Ctrl+T"), self, self.add_tab)
        QShortcut(QKeySequence("Ctrl+W"), self, self.close_current_tab)
        QShortcut(QKeySequence("Ctrl+Tab"), self, lambda: self.cycle_tab(1))
        QShortcut(QKeySequence("Ctrl+Shift+Tab"), self, lambda: self.cycle_tab(-1))
        self.install_background_menu()
        self.workspace = WorkspaceController(self, splitter)
        self.workspace.start()
        self.address_suggestions = AddressSuggestions(self)
        QApplication.instance().focusChanged.connect(self.track_navigation_pane)
        install_features(self)
        self.add_toolbar_action("icon_color", "Farbe der Toolbar-Icons ändern", self.choose_icon_color)
        self.install_theme_menu()
        self.add_toolbar_action("settings", "Browser-Einstellungen öffnen", self.show_settings)

    def install_background_menu(self):
        path = self.settings.value("appearance/startBackground", "", str)
        self.start_background = self.read_background(path) if path else QPixmap()
        self.background_menu = QMenu(self)
        self.background_menu.setObjectName("backgroundMenu")
        self.background_menu.addAction("Hintergrundbild auswählen …", self.choose_background)
        self.reset_background_action = self.background_menu.addAction(
            "Theme-Hintergrund verwenden", lambda: self.set_start_background("", QPixmap())
        )
        self.reset_background_action.setEnabled(bool(path))

    def read_background(self, path):
        reader = QImageReader(path)
        reader.setAutoTransform(True)
        return QPixmap.fromImage(reader.read())

    def choose_background(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Hintergrundbild auswählen",
            self.settings.value("appearance/startBackground", "", str),
            "Bilder (*.png *.jpg *.jpeg *.webp *.bmp)",
        )
        if not path:
            return
        background = self.read_background(path)
        if background.isNull():
            QMessageBox.warning(self, "Hintergrundbild", "Das Bild konnte nicht geöffnet werden.")
            return
        self.set_start_background(path, background)

    def set_start_background(self, path, background):
        self.start_background = background
        self.settings.setValue("appearance/startBackground", path)
        self.reset_background_action.setEnabled(bool(path))
        for index in range(self.pages.count()):
            self.pages.widget(index).home.set_background(background)

    def install_theme_menu(self):
        self.theme_menu = QMenu(self)
        self.theme_menu.setObjectName("themeMenu")
        self.theme_menu.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.theme_menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.theme_actions = QActionGroup(self.theme_menu)
        for theme in THEMES:
            action = self.theme_menu.addAction(theme)
            action.setCheckable(True)
            self.theme_actions.addAction(action)
        self.theme_actions.triggered.connect(lambda action: self.set_theme(action.text()))
        self.theme_menu.addSeparator()
        self.mode_actions = QActionGroup(self.theme_menu)
        for key, name in MODES.items():
            action = self.theme_menu.addAction(name)
            action.setData(key)
            action.setCheckable(True)
            self.mode_actions.addAction(action)
        self.mode_actions.triggered.connect(lambda action: self.set_theme(self.theme_name, mode=action.data()))
        self.theme_menu.addSeparator()
        focus_action = self.theme_menu.addAction("Fokusmodus")
        focus_action.setShortcut(QKeySequence("Ctrl+Shift+F"))
        focus_action.triggered.connect(self.toggle_focus_mode)
        self.addAction(focus_action)
        self.theme_button_action = self.add_toolbar_action(
            "theme", "Browser-Design wechseln", self.show_theme_menu
        )
        self.set_theme(self.settings.value("appearance/theme", "Graphit", str))

    def show_theme_menu(self):
        button = self.toolbar.widgetForAction(self.theme_button_action)
        x = button.width() - self.theme_menu.sizeHint().width()
        self.theme_menu.popup(button.mapToGlobal(QPoint(x, button.height())))

    def show_settings(self):
        dialog = BrowserSettings(self.theme_name, self.theme_accent, self.color_mode, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_theme(dialog.theme.currentText(), dialog.accent, dialog.mode.currentData())
        dialog.deleteLater()

    def set_theme(self, theme, accent=None, mode=None):
        if theme not in THEMES:
            theme = "Graphit"
        self.theme_name = theme
        if accent in ACCENTS:
            self.theme_accent = accent
        if mode in MODES:
            self.color_mode = mode
        colors = theme_colors(theme, self.theme_accent, self.color_mode)
        palette = self.palette()
        roles = QPalette.ColorRole
        for role, key in (
            (roles.Window, "tab_strip"), (roles.Base, "address"), (roles.Button, "toolbar_top"),
            (roles.WindowText, "foreground"), (roles.Text, "foreground"),
            (roles.ButtonText, "foreground"), (roles.HighlightedText, "foreground"),
            (roles.PlaceholderText, "muted"), (roles.Highlight, "pressed"),
        ):
            color = QColor(colors[key])
            palette.setColor(role, color if color.isValid() else QColor(colors["toolbar_top"]))
        self.setPalette(palette)
        self.setStyleSheet(CHROME_STYLE.format(**colors))
        self.address_suggestions.set_colors(colors)
        self.tab_bar.set_theme_colors(colors)
        self.refresh_icons()
        for action in self.theme_actions.actions():
            action.setChecked(action.text() == theme)
        for action in self.mode_actions.actions():
            action.setChecked(action.data() == self.color_mode)
        self.settings.setValue("appearance/theme", theme)
        self.settings.setValue("appearance/accent", self.theme_accent)
        self.settings.setValue("appearance/mode", self.color_mode)
        self.set_focus_mode(False)

    def toggle_focus_mode(self):
        self.set_focus_mode(not self.focus_mode)

    def set_focus_mode(self, enabled):
        self.focus_mode = enabled
        self.toolbar.setVisible(not enabled)
        self.tab_strip.setVisible(not enabled)
        self.workspace.sync_visibility()
        if enabled:
            self.pages.currentWidget().focus_content()

    def add_toolbar_action(self, icon_name, label, callback):
        action = self.toolbar.addAction(self.toolbar_icon(icon_name), label)
        action.setProperty("toolbarIconName", icon_name)
        action.setToolTip(label)
        action.triggered.connect(callback)
        return action

    def toolbar_icon(self, icon_name, size=None, color=None):
        source = (ICON_DIR / f"{icon_name}.svg").read_text(encoding="utf-8")
        color = self.display_icon_color() if color is None else color
        renderer = QSvgRenderer(source.replace("currentColor", color.name()).encode())
        icon = QIcon()
        if size is None:
            size = self.toolbar.iconSize()
        for scale in (1, 2, 3):
            pixmap = QPixmap(size * scale)
            pixmap.fill(Qt.GlobalColor.transparent)
            with QPainter(pixmap) as painter:
                renderer.render(painter)
            pixmap.setDevicePixelRatio(scale)
            icon.addPixmap(pixmap)
        return icon

    def display_icon_color(self):
        if self.color_mode == "light" and self.icon_color.lightness() >= 170:
            if self.icon_color.name() == "#ffffff":
                return QColor("#26364f")
            return self.icon_color.darker(175)
        return self.icon_color

    def update_add_tab_icon(self):
        icon = self.toolbar_icon("new_tab", ADD_ICON_SIZE, self.display_icon_color().darker(114))
        self.tab_strip.add_button.setIcon(icon)

    def choose_icon_color(self):
        previous_color = self.icon_color
        dialog = QColorDialog(previous_color, self)
        dialog.setPalette(self.palette())
        dialog.setWindowTitle("Icon-Farbe ändern")
        dialog.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog)
        dialog.currentColorChanged.connect(self.preview_icon_color)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_icon_color(dialog.selectedColor())
        else:
            self.preview_icon_color(previous_color)
        dialog.deleteLater()

    def set_icon_color(self, color):
        if not color.isValid():
            return
        self.preview_icon_color(color)
        self.settings.setValue("appearance/iconColor", color.name())

    def preview_icon_color(self, color):
        if not color.isValid() or color == self.icon_color:
            return
        self.icon_color = color
        self.refresh_icons()

    def refresh_icons(self):
        for action in self.toolbar.actions():
            icon_name = action.property("toolbarIconName")
            if icon_name:
                action.setIcon(self.toolbar_icon(icon_name))
        search_icon = self.toolbar_icon("search", SEARCH_ICON_SIZE)
        background_icon = self.toolbar_icon("edit_background", QSize(20, 20))
        for index in range(self.pages.count()):
            tab = self.pages.widget(index)
            tab.search_button.setIcon(search_icon)
            tab.background_button.setIcon(background_icon)
        self.tab_bar.set_close_icon(self.toolbar_icon("close_tab", CLOSE_ICON_SIZE))
        self.tab_bar.set_fallback_icon(self.toolbar_icon("default_tab", FAVICON_SIZE))
        self.update_add_tab_icon()
        self.workspace.refresh_icons()

    def current_view(self):
        tab = self.pages.currentWidget()
        return tab.view if tab else None

    def navigation_view(self):
        return self.workspace.split.view if self.right_navigation else self.current_view()

    def navigation_stack(self):
        return self.workspace.split.content if self.right_navigation else self.pages.currentWidget()

    def displayed_url(self, view):
        if view is None:
            return QUrl()
        split = self.workspace.split
        stack = split.content if view is split.view else view.parentWidget()
        url = view.url()
        return url if stack.currentWidget() is view and url.scheme() != "about" else QUrl()

    def refresh_navigation_actions(self):
        view = self.navigation_view()
        history = view.history() if view else None
        shown = view is not None and self.navigation_stack().currentWidget() is view
        has_web_page = bool(view and not view.url().isEmpty() and view.url().scheme() != "about")
        self.back_action.setEnabled(shown and (has_web_page or self.right_navigation))
        self.forward_action.setEnabled(
            (shown and history.canGoForward()) or (not shown and has_web_page)
        )
        self.reload_action.setEnabled(shown and has_web_page)

    def navigate_history(self, back):
        view = self.navigation_view()
        if view is None:
            return
        stack = self.navigation_stack()
        history = view.history()
        if not back:
            if stack.currentWidget() is not view:
                stack.setCurrentWidget(view)
                view.setFocus()
                self.sync_address()
            elif history.canGoForward():
                view.forward()
        elif stack.currentWidget() is view:
            if history.canGoBack() and history.backItem().url().scheme() != "about":
                view.back()
            elif self.right_navigation:
                self.workspace.show_split_picker(keep_owner=True)
                self.select_navigation_pane(True)
                self.sync_address()
            else:
                stack.setCurrentWidget(stack.home)
                stack.focus_content()
                self.sync_address()

    def track_navigation_pane(self, _, focused):
        self.set_address_field_state("editing", focused is self.address)
        if focused is None:
            return
        split = self.workspace.split
        if self.workspace.is_split_visible() and split.isAncestorOf(focused):
            self.select_navigation_pane(True)
        elif self.pages.isAncestorOf(focused):
            self.select_navigation_pane(False)

    def set_address_field_state(self, name, value):
        field = self.address_field
        if field.property(name) != value:
            field.setProperty(name, value)
            field.style().unpolish(field)
            field.style().polish(field)
            field.update()

    def select_navigation_pane(self, right):
        right = self.workspace.is_split_visible() and right
        if self.right_navigation != right:
            self.right_navigation = right
            suggestions = getattr(self, "address_suggestions", None)
            if suggestions is not None:
                suggestions.popup().hide()
            self.sync_address()

    def switch_address_side(self):
        self.select_navigation_pane(not self.right_navigation)
        self.focus_address()

    def update_split_toolbar(self, visible):
        self.other_address.setVisible(visible)
        self.select_navigation_pane(self.right_navigation if visible else False)
        self.update_other_address()

    def update_other_address(self):
        if self.workspace.is_split_visible():
            other = self.current_view() if self.right_navigation else self.workspace.split.view
            side = "Links" if self.right_navigation else "Rechts"
            url = self.displayed_url(other).toDisplayString()
            text = f"{side} · {url or 'Neuer Tab'}"
            self.other_address.setText(self.other_address.fontMetrics().elidedText(
                text, Qt.TextElideMode.ElideRight, 163,
            ))
            self.other_address.setToolTip(f"{side}: {url or 'Neuer Tab'} · Zum Bearbeiten anklicken")
            adjective = "linken" if self.right_navigation else "rechten"
            self.other_address.setAccessibleName(f"Adresse der {adjective} Seite bearbeiten")

    def add_tab(self):
        search_icon = self.toolbar_icon("search", SEARCH_ICON_SIZE)
        background_icon = self.toolbar_icon("edit_background", QSize(20, 20))
        tab = BrowserTab(search_icon, background_icon, self.background_menu, self.navigate_text, self.pages)
        view = tab.view
        view.urlChanged.connect(lambda _: self.tab_url_changed(tab))
        view.loadFinished.connect(lambda _: self.tab_url_changed(tab))
        view.titleChanged.connect(lambda title: self.update_tab_title(tab, title))
        view.iconChanged.connect(lambda icon: self.update_tab_favicon(tab, icon))
        view.page().newWindowRequested.connect(self.open_requested_tab)
        self.attach_tab(tab)
        tab.focus_content()
        return view

    def attach_tab(self, tab):
        tab.home.set_background(self.start_background)
        tab.search_button.setIcon(self.toolbar_icon("search", SEARCH_ICON_SIZE))
        tab.background_button.setIcon(self.toolbar_icon("edit_background", QSize(20, 20)))
        tab.set_workspace_home(self.workspace.state["links"], self.open_url)
        self.pages.addWidget(tab)
        index = self.tab_bar.addTab("Neuer Tab")
        self.tab_bar.install_tab_controls(
            index, self.toolbar_icon("close_tab", CLOSE_ICON_SIZE),
            self.toolbar_icon("default_tab", FAVICON_SIZE),
        )
        self.tab_bar.setTabData(index, tab)
        self.update_pin(index)
        self.update_tab_title(tab, tab.view.title())
        self.update_tab_favicon(tab, tab.view.icon())
        self.tab_strip.position_controls()
        self.tab_bar.setCurrentIndex(index)
        self.workspace.schedule_save()

    def detach_workspace_tabs(self):
        tabs = [self.tab_bar.tabData(index) for index in range(self.tab_bar.count())]
        for index in range(self.tab_bar.count() - 1, -1, -1):
            self.tab_bar.removeTab(index)
            self.pages.removeWidget(tabs[index])
        return tabs

    def toggle_pin(self, tab):
        index = self.tab_index(tab)
        tab.pinned = not tab.pinned
        self.update_pin(index)
        target = sum(
            self.tab_bar.tabData(other).pinned
            for other in range(self.tab_bar.count()) if other != index
        )
        self.tab_bar.moveTab(index, target)
        self.workspace.schedule_save()

    def update_pin(self, index):
        label = self.tab_bar.tabButton(index, QTabBar.ButtonPosition.LeftSide)
        label.pinned = self.tab_bar.tabData(index).pinned
        label.update()

    def select_tab(self, index):
        tab = self.tab_bar.tabData(index)
        if tab is not None:
            previous = self.pages.currentWidget()
            if previous is not None and previous is not tab:
                previous.capture_thumbnail()
            self.pages.setCurrentWidget(tab)
        self.sync_address()
        self.refresh_link_availability()
        if not self.workspace.restoring:
            self.workspace.sync_visibility()
        self.workspace.schedule_save()

    def tab_url_changed(self, tab):
        if self.tab_index(tab) >= 0:
            self.sync_address(tab.view)
            self.refresh_link_availability()
            self.workspace.schedule_save()

    def refresh_link_availability(self):
        view = self.current_view()
        self.workspace.sidebar.add_link.setEnabled(bool(view and web_url(view)))

    def cycle_tab(self, offset):
        count = self.tab_bar.count()
        if count > 1:
            self.tab_bar.setCurrentIndex((self.tab_bar.currentIndex() + offset) % count)

    def open_requested_tab(self, request):
        if not request.isUserInitiated():
            return
        previous_index = self.tab_bar.currentIndex()
        view = self.add_tab()
        request.openIn(view.page())
        if request.destination() == QWebEngineNewWindowRequest.DestinationType.InNewBackgroundTab:
            self.tab_bar.setCurrentIndex(previous_index)

    def update_tab_title(self, tab, title):
        index = self.tab_index(tab)
        if index >= 0:
            self.tab_bar.set_title(index, title or "Neuer Tab")

    def update_tab_favicon(self, tab, icon):
        index = self.tab_index(tab)
        if index >= 0:
            self.tab_bar.set_favicon(index, icon)

    def tab_index(self, tab):
        for index in range(self.tab_bar.count()):
            if self.tab_bar.tabData(index) is tab:
                return index
        return -1

    def close_current_tab(self):
        self.close_tab(self.tab_bar.currentIndex())

    def close_tab(self, index):
        tab = self.tab_bar.tabData(index)
        if tab is None:
            return
        if self.workspace.close_split_owner(tab):
            return
        self.tab_bar.removeTab(index)
        self.pages.removeWidget(tab)
        tab.deleteLater()
        if self.tab_bar.count() == 0:
            self.add_tab()
        else:
            self.tab_strip.position_controls()
            self.workspace.schedule_save()

    def closeEvent(self, event):
        self.workspace.save()
        super().closeEvent(event)

    def focus_address(self):
        self.address.setFocus()
        self.address.selectAll()

    def show_address(self):
        self.set_focus_mode(False)
        self.focus_address()

    def sync_address(self, changed_view=None):
        view = self.navigation_view()
        self.update_other_address()
        self.refresh_navigation_actions()
        if changed_view is not None and changed_view is not view:
            return
        self.address.setText(self.displayed_url(view).toDisplayString())
        self.address.setPlaceholderText(
            "Rechts suchen oder Adresse eingeben" if self.right_navigation else "Adresse eingeben oder suchen"
        )

    def navigate(self):
        if self.right_navigation:
            self.workspace.split.navigate_text(self.address.text())
        else:
            self.navigate_text(self.address.text())

    def navigate_text(self, text):
        url = self.resolve_entry(text)
        if url is not None:
            self.open_url(url)

    def resolve_entry(self, text):
        entry = text.strip()
        if not entry:
            return None
        url = QUrl.fromUserInput(entry)
        host = url.host()
        has_web_host = host and (
            "." in host or ":" in host or host == "localhost" or "://" in entry
        )
        if not url.isValid() or url.scheme() not in ("http", "https") or not has_web_host:
            url = QUrl("https://duckduckgo.com/")
            query = QUrlQuery()
            query.addQueryItem("q", entry)
            url.setQuery(query)
        return url

    def open_url(self, url, tab=None):
        tab = tab or self.pages.currentWidget()
        if tab.currentWidget() is tab.home and not tab.view.url().isEmpty():
            tab.view.loadFinished.connect(
                lambda _: tab.view.history().clear(), Qt.ConnectionType.SingleShotConnection,
            )
        tab.setCurrentWidget(tab.view)
        tab.view.setUrl(url)
        tab.view.setFocus()
