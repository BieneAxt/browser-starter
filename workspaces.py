import json
from uuid import uuid4

from PySide6.QtCore import QObject, QPoint, QTimer, Qt, QUrl
from PySide6.QtGui import QPixmap
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QHBoxLayout, QInputDialog, QLabel, QListWidget, QListWidgetItem,
    QMenu, QPlainTextEdit, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

from tab_overview import TabOverview, TabPreview, TabPreviewGrid


def read_setting(settings, key, fallback):
    try:
        value = json.loads(settings.value(key, "", str))
    except ValueError:
        return fallback
    return value if isinstance(value, type(fallback)) else fallback


def web_url(view):
    url = view.url()
    if url.isEmpty():
        url = view.page().requestedUrl()
    return url.toString(QUrl.ComponentFormattingOption.FullyEncoded) if url.scheme() in ("http", "https") else ""


class WorkspaceSidebar(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("workspaceSidebar")
        self.setMinimumWidth(210)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        header = QHBoxLayout()
        self.note_icon = QLabel()
        header.addWidget(self.note_icon)
        title = QLabel("Notizen")
        title.setObjectName("workspaceSectionTitle")
        header.addWidget(title, 1)
        self.close_button = QToolButton()
        self.close_button.setToolTip("Seitenleiste schließen")
        self.close_button.setAccessibleName("Seitenleiste schließen")
        header.addWidget(self.close_button)
        layout.addLayout(header)
        self.note = QPlainTextEdit()
        self.note.setAccessibleName("Workspace-Notizen")
        self.note.setPlaceholderText("Notiz für diesen Workspace schreiben …")
        layout.addWidget(self.note, 1)

        link_header = QHBoxLayout()
        self.link_toggle = QToolButton()
        self.link_toggle.setCheckable(True)
        self.link_toggle.setText("Gespeicherte Links")
        self.link_toggle.setArrowType(Qt.ArrowType.RightArrow)
        self.link_toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        link_header.addWidget(self.link_toggle, 1)
        self.add_link = QToolButton()
        self.add_link.setToolTip("Aktuelle Seite speichern")
        self.add_link.setAccessibleName("Aktuelle Seite speichern")
        self.remove_link = QToolButton()
        self.remove_link.setToolTip("Ausgewählten Link entfernen")
        self.remove_link.setAccessibleName("Ausgewählten Link entfernen")
        link_header.addWidget(self.add_link)
        link_header.addWidget(self.remove_link)
        layout.addLayout(link_header)
        self.links = QListWidget()
        self.links.setAccessibleName("Gespeicherte Links")
        self.links.setMaximumHeight(155)
        layout.addWidget(self.links)
        self.empty_links = QLabel("Noch keine Links gespeichert.")
        layout.addWidget(self.empty_links)
        self.link_toggle.toggled.connect(self.sync_links)
        self.links.currentRowChanged.connect(lambda row: self.remove_link.setEnabled(row >= 0))
        self.remove_link.setEnabled(False)
        self.sync_links()

    def sync_links(self):
        expanded = self.link_toggle.isChecked()
        has_links = self.links.count() > 0
        self.link_toggle.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.link_toggle.setText(f"Links ({self.links.count()})" if has_links else "Links")
        self.links.setVisible(expanded and has_links)
        self.empty_links.setVisible(expanded and not has_links)
        self.remove_link.setVisible(expanded and has_links)


class SplitPane(QWidget):
    def __init__(self, window):
        super().__init__()
        self.setObjectName("workspaceSplit")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.pick_tab = QToolButton()
        self.pick_tab.setToolTip("Tab für die rechte Ansicht auswählen")
        self.pick_tab.setAccessibleName("Tab für die rechte Ansicht auswählen")
        window.address_layout.addWidget(self.pick_tab)
        self.close_button = QToolButton()
        self.close_button.setToolTip("Rechte Ansicht schließen")
        self.close_button.setAccessibleName("Rechte Ansicht schließen")
        window.address_layout.addWidget(self.close_button)
        self.content = QStackedWidget()
        self.view = QWebEngineView()
        self.content.addWidget(self.view)
        self.picker = None
        layout.addWidget(self.content, 1)
        self.view.page().newWindowRequested.connect(window.open_requested_tab)
        self.resolve_entry = window.resolve_entry

    def navigate_text(self, text):
        url = self.resolve_entry(text)
        if url is not None:
            self.show_view()
            self.view.setUrl(url)
            self.view.setFocus()

    def show_picker(self, picker):
        if self.picker is not None:
            self.show_view()
            self.content.removeWidget(self.picker)
            self.picker.deleteLater()
        self.picker = picker
        self.content.addWidget(picker)
        self.content.setCurrentWidget(picker)

    def show_view(self):
        self.content.setCurrentWidget(self.view)


class WorkspaceController(QObject):
    def __init__(self, window, splitter):
        super().__init__(window)
        self.window = window
        self.settings = window.settings
        self.names = read_setting(self.settings, "workspaces/names", {"standard": "Standard"})
        self.names["standard"] = "Ohne Workspace"
        self.current_id = self.settings.value("workspaces/current", "", str)
        if self.current_id not in self.names:
            self.current_id = next(iter(self.names))
        self.state = {}
        self.live_tabs = {}
        self.split_owner = None
        self.restoring = True
        self.dirty = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.save)

        self.sidebar = WorkspaceSidebar()
        self.split = SplitPane(window)
        splitter.addWidget(self.split)
        splitter.addWidget(self.sidebar)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 0)
        self.splitter = splitter
        self.sidebar.hide()
        self.split.hide()

        self.sidebar.add_link.clicked.connect(lambda: self.save_link())
        self.sidebar.close_button.clicked.connect(self.toggle_sidebar)
        self.sidebar.remove_link.clicked.connect(self.remove_link)
        self.sidebar.links.itemActivated.connect(
            lambda item: self.window.open_url(QUrl(item.data(Qt.ItemDataRole.UserRole)))
        )
        self.sidebar.note.textChanged.connect(self.note_changed)
        self.split.view.urlChanged.connect(self.split_url_changed)
        self.split.view.loadFinished.connect(lambda _: self.split_url_changed())
        self.split.view.titleChanged.connect(self.update_split_label)
        self.split.view.iconChanged.connect(self.update_split_label)
        self.split.close_button.clicked.connect(self.close_split)
        self.split.pick_tab.clicked.connect(self.show_split_picker)
        splitter.splitterMoved.connect(self.store_split_ratio)

        self.button = window.tab_strip.workspace_button
        self.button.clicked.connect(self.show_menu)
        window.tab_strip.leave_workspace.clicked.connect(lambda: self.switch("standard"))
        self.sidebar_action = window.add_toolbar_action("note", "Workspace-Notizen und Links", self.toggle_sidebar)
        self.split_action = window.add_toolbar_action("split", "Split View", self.toggle_split)
        window.toolbar.widgetForAction(self.split_action).setObjectName("splitToggle")
        self.overview_action = window.add_toolbar_action("tab_overview", "Tab-Übersicht öffnen", self.show_tab_overview)
        for action in (self.sidebar_action, self.split_action):
            action.setCheckable(True)
        self.refresh_icons()
        window.tab_bar.tabMoved.connect(self.schedule_save)
        window.tab_bar.splitCloseRequested.connect(self.close_split)
        window.tab_bar.splitSideClicked.connect(window.select_navigation_pane)
        window.tab_bar.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        window.tab_bar.customContextMenuRequested.connect(self.show_tab_menu)

    def start(self):
        self.restore()

    def refresh_icons(self):
        self.button.setIcon(self.window.toolbar_icon("workspace"))
        self.window.tab_strip.leave_workspace.setIcon(self.window.toolbar_icon("close_tab"))
        self.sidebar.add_link.setIcon(self.window.toolbar_icon("new_tab"))
        self.sidebar.remove_link.setIcon(self.window.toolbar_icon("close_tab"))
        self.sidebar.close_button.setIcon(self.window.toolbar_icon("close_tab"))
        self.sidebar.note_icon.setPixmap(self.window.toolbar_icon("note").pixmap(18, 18))
        self.split.close_button.setIcon(self.window.toolbar_icon("close_tab"))
        self.split.pick_tab.setIcon(self.window.toolbar_icon("tab_overview"))
        self.update_split_indicator()

    def show_menu(self):
        menu = QMenu(self.button)
        menu.setObjectName("workspaceMenu")
        keys = ["standard"] + [key for key in self.names if key != "standard"]
        for key in keys:
            name = self.names[key]
            action = menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(key == self.current_id)
            action.triggered.connect(lambda checked=False, key=key: self.switch(key))
        menu.addSeparator()
        menu.addAction("Neuer Workspace …", self.create)
        if self.current_id != "standard":
            menu.addAction("Workspace umbenennen …", self.rename)
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(self.button.mapToGlobal(QPoint(0, self.button.height())))

    def create(self):
        name, ok = QInputDialog.getText(self.window, "Neuer Workspace", "Name des Workspaces")
        if ok and name.strip():
            key = uuid4().hex
            self.names[key] = name.strip()[:80]
            self.save_catalog()
            self.switch(key)

    def rename(self):
        name, ok = QInputDialog.getText(
            self.window, "Workspace umbenennen", "Name des Workspaces",
            text=self.names[self.current_id],
        )
        if ok and name.strip():
            self.names[self.current_id] = name.strip()[:80]
            self.save_catalog()
            self.update_button()

    def save_catalog(self):
        self.settings.setValue("workspaces/names", json.dumps(self.names, ensure_ascii=False))

    def update_button(self):
        name = self.names[self.current_id]
        active = self.current_id != "standard"
        title = f"Workspace: {name}" if active else "Workspaces"
        self.button.setText(self.button.fontMetrics().elidedText(title, Qt.TextElideMode.ElideRight, 139) + " ▾")
        self.button.setToolTip(title if active else "Workspace erstellen oder öffnen")
        self.window.tab_strip.leave_workspace.setVisible(active)
        self.window.tab_strip.position_controls()

    def switch(self, key):
        if key == self.current_id:
            return
        self.save()
        self.window.pages.currentWidget().capture_thumbnail()
        self.restoring = True
        self.split_owner = None
        self.window.tab_bar.set_split_pair(-1)
        self.live_tabs[self.current_id] = self.window.detach_workspace_tabs()
        self.current_id = key
        self.restore()

    def restore(self):
        self.restoring = True
        self.dirty = False
        self.state = read_setting(self.settings, f"workspaces/state/{self.current_id}", {})
        self.state.setdefault("links", [])
        self.state.setdefault("note", "")
        self.state.setdefault("sidebar", False)
        self.state.setdefault("split", False)
        self.state.setdefault("split_url", "")
        self.state.setdefault("split_ratio", 0.5)
        self.settings.setValue("workspaces/current", self.current_id)
        self.update_button()
        self.sidebar.note.setPlainText(self.state["note"])
        self.refresh_links()

        tabs = self.live_tabs.pop(self.current_id, None)
        if tabs is None:
            for entry in self.state.get("tabs", []):
                view = self.window.add_tab()
                self.window.pages.currentWidget().pinned = bool(entry.get("pinned"))
                self.window.update_pin(self.window.tab_bar.currentIndex())
                if entry.get("url"):
                    view.setUrl(QUrl(entry["url"]))
        else:
            for tab in tabs:
                self.window.attach_tab(tab)
        if not self.window.tab_bar.count():
            self.window.add_tab()
        index = min(max(0, self.state.get("active", 0)), self.window.tab_bar.count() - 1)
        self.window.tab_bar.setCurrentIndex(index)
        if self.state["split"]:
            owner = min(max(0, self.state.get("split_owner", index)), self.window.tab_bar.count() - 1)
            self.split_owner = self.window.tab_bar.tabData(owner)
        else:
            self.split_owner = None
        self.window.pages.currentWidget().focus_content()
        self.refresh_home()
        self.sync_visibility()
        self.split.view.stop()
        url = self.state["split_url"] if self.state["split"] else ""
        self.split.view.setUrl(QUrl(url or "about:blank"))
        self.split.show_view()
        if self.state["split"] and not url:
            self.show_split_picker(keep_owner=True)
        self.update_split_label()
        self.restoring = False

    def schedule_save(self):
        if not self.restoring:
            self.dirty = True
            self.timer.start()

    def save(self):
        if self.restoring or not self.dirty:
            return
        self.timer.stop()
        self.dirty = False
        tabs = [self.window.tab_bar.tabData(index) for index in range(self.window.tab_bar.count())]
        self.state["tabs"] = [
            {"url": web_url(tab.view), "title": tab.view.title() or "Neuer Tab", "pinned": tab.pinned}
            for tab in tabs
        ]
        self.state["active"] = self.window.tab_bar.currentIndex()
        self.state["split_owner"] = self.window.tab_index(self.split_owner) if self.split_owner else -1
        self.settings.setValue(
            f"workspaces/state/{self.current_id}", json.dumps(self.state, ensure_ascii=False)
        )
        self.settings.sync()

    def note_changed(self):
        if not self.restoring:
            self.state["note"] = self.sidebar.note.toPlainText()
            self.schedule_save()

    def save_link(self, view=None):
        view = view or self.window.current_view()
        url = web_url(view)
        if not url or any(link["url"] == url for link in self.state["links"]):
            return
        self.state["links"].append({"title": view.title() or url, "url": url})
        self.refresh_links()
        self.sidebar.link_toggle.setChecked(True)
        self.refresh_home()
        self.schedule_save()

    def remove_link(self):
        row = self.sidebar.links.currentRow()
        if row >= 0:
            self.state["links"].pop(row)
            self.refresh_links()
            self.refresh_home()
            self.schedule_save()

    def refresh_links(self):
        self.sidebar.links.clear()
        for link in self.state["links"]:
            item = QListWidgetItem(link["title"], self.sidebar.links)
            item.setData(Qt.ItemDataRole.UserRole, link["url"])
            item.setToolTip(link["url"])
        self.sidebar.sync_links()

    def refresh_home(self):
        for index in range(self.window.pages.count()):
            tab = self.window.pages.widget(index)
            tab.set_workspace_home(self.state["links"], self.window.open_url)
        self.window.refresh_link_availability()

    def sync_visibility(self):
        sidebar_open = self.state["sidebar"]
        split_open = self.is_split_visible()
        show_sidebar = sidebar_open and not self.window.focus_mode
        visibility_changed = self.sidebar.isHidden() == show_sidebar or self.split.isHidden() == split_open
        self.sidebar.setVisible(show_sidebar)
        self.split.setVisible(split_open)
        for control in (self.split.pick_tab, self.split.close_button):
            control.setVisible(split_open)
        self.window.update_split_toolbar(split_open)
        self.sidebar_action.setChecked(sidebar_open)
        self.update_split_indicator()
        if visibility_changed:
            width = max(660, self.splitter.width())
            sidebar_width = min(265, width // 3) if show_sidebar else 0
            split_width = round((width - sidebar_width) * self.state["split_ratio"]) if split_open else 0
            self.splitter.setSizes([width - sidebar_width - split_width, split_width, sidebar_width])

    def update_split_indicator(self):
        active = self.is_split_visible()
        self.split_action.setChecked(active)
        self.split_action.setIcon(self.window.toolbar_icon("split_active" if active else "split"))
        label = "Split View schließen" if active else "Split View öffnen"
        self.split_action.setText(label)
        self.split_action.setToolTip(label)

    def is_split_visible(self):
        return self.split_owner is not None and self.window.pages.currentWidget() is self.split_owner

    def update_split_label(self):
        if self.split_owner is None:
            self.window.tab_bar.set_split_pair(-1)
        else:
            index = self.window.tab_index(self.split_owner)
            if self.split.content.currentWidget() is self.split.picker:
                self.window.tab_bar.set_split_pair(index, "Tab auswählen")
            else:
                url = self.state.get("split_url", "")
                view = self.split.view
                title = view.title() if url and web_url(view) == url else ""
                self.window.tab_bar.set_split_pair(
                    index, title or QUrl(url).host() or "Neuer Tab", view.icon(),
                )
        self.window.tab_strip.position_controls()

    def store_split_ratio(self, _, index):
        if index == 1 and self.is_split_visible():
            left, right, _ = self.splitter.sizes()
            if left and right:
                self.state["split_ratio"] = right / (left + right)
                self.schedule_save()

    def toggle_sidebar(self):
        self.state["sidebar"] = not self.state["sidebar"]
        self.sync_visibility()
        self.schedule_save()

    def toggle_split(self):
        if self.is_split_visible():
            self.close_split()
        else:
            self.state["split_ratio"] = 0.5
            self.show_split_picker()

    def close_split(self):
        self.split_owner = None
        self.state["split"] = False
        self.update_split_label()
        self.sync_visibility()
        self.window.pages.currentWidget().focus_content()
        self.schedule_save()

    def open_split(self, url=""):
        self.split_owner = self.window.pages.currentWidget()
        self.state["split"] = True
        self.state["split_url"] = url
        self.sync_visibility()
        self.split.show_view()
        target = QUrl(url or "about:blank")
        if self.split.view.url() != target:
            self.split.view.setUrl(target)
        self.update_split_label()
        self.window.select_navigation_pane(True)
        if not url:
            self.window.focus_address()
        else:
            self.split.view.setFocus()
        self.window.sync_address()
        self.schedule_save()

    def show_split_picker(self, *, keep_owner=False):
        if not keep_owner:
            self.split_owner = self.window.pages.currentWidget()
        self.state["split"] = True
        self.sync_visibility()
        sections = self.preview_sections()
        entries = [entry for _, tabs in sections for entry in tabs]
        picker = TabPreviewGrid(sections, split_only=True, parent=self.split)
        picker.chosen.connect(lambda number, _: self.open_split(entries[number].url))
        self.split.show_picker(picker)
        self.update_split_label()
        self.window.sync_address()
        self.schedule_save()

    def split_url_changed(self):
        self.window.sync_address(self.split.view)
        if not self.restoring and self.state["split"]:
            url = web_url(self.split.view)
            if url:
                self.state["split_url"] = url
                self.update_split_label()
                self.schedule_save()

    def close_split_owner(self, tab):
        if tab is not self.split_owner:
            return False
        url = self.state["split_url"] if self.split.content.currentWidget() is self.split.view else ""
        self.close_split()
        if url:
            self.window.open_url(QUrl(url), tab)
        return bool(url)

    def preview_sections(self):
        self.window.pages.currentWidget().capture_thumbnail()
        keys = [self.current_id] + [key for key in self.names if key != self.current_id]
        sections = [(self.names[key], self.tab_previews(key)) for key in keys]
        return [(name, tabs) for name, tabs in sections if tabs]

    def show_tab_overview(self):
        sections = self.preview_sections()
        entries = [entry for _, tabs in sections for entry in tabs]
        dialog = TabOverview(sections, self.window)
        dialog.chosen.connect(lambda number, split: self.use_tab_preview(entries[number], split))
        dialog.exec()
        dialog.deleteLater()

    def tab_previews(self, key):
        fallback = self.window.toolbar_icon("default_tab")
        if key == self.current_id:
            bar = self.window.tab_bar
            tabs = [bar.tabData(index) for index in range(bar.count())]
        else:
            tabs = self.live_tabs.get(key)
        if tabs is not None:
            return [
                TabPreview(key, index, tab.view.title() or "Neuer Tab", web_url(tab.view),
                           tab.thumbnail, fallback if tab.view.icon().isNull() else tab.view.icon())
                for index, tab in enumerate(tabs)
            ]
        state = read_setting(self.settings, f"workspaces/state/{key}", {})
        return [
            TabPreview(key, index, entry.get("title") or QUrl(entry["url"]).host() or "Neuer Tab",
                       entry["url"], QPixmap(), fallback)
            for index, entry in enumerate(state.get("tabs", []))
        ]

    def use_tab_preview(self, entry, split):
        if split:
            self.open_split(entry.url)
        else:
            self.switch(entry.workspace)
            self.window.tab_bar.setCurrentIndex(entry.index)
            self.window.pages.currentWidget().focus_content()

    def show_tab_menu(self, point):
        index = self.window.tab_bar.tabAt(point)
        if index < 0:
            return
        tab = self.window.tab_bar.tabData(index)
        menu = QMenu(self.window.tab_bar)
        menu.setObjectName("workspaceMenu")
        menu.addAction("Tab lösen" if tab.pinned else "Tab anpinnen", lambda: self.window.toggle_pin(tab))
        menu.addAction("Als Workspace-Link speichern", lambda: self.save_link(tab.view)).setEnabled(bool(web_url(tab.view)))
        menu.addAction("Rechts im Split View öffnen", lambda: self.open_split(web_url(tab.view)))
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(self.window.tab_bar.mapToGlobal(point))
