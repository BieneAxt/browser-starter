from PySide6.QtCore import QEvent, QModelIndex, QPoint, QRect, QSize, Qt, QUrl, QUrlQuery
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QCompleter, QListView

from workspaces import web_url


class AddressSuggestions(QCompleter):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.editor = window.address
        self.results = QStandardItemModel(self)
        self.setModel(self.results)
        self.setCompletionMode(QCompleter.CompletionMode.UnfilteredPopupCompletion)
        self.setMaxVisibleItems(7)
        self.list_view = QListView()
        self.list_view.setIconSize(QSize(16, 16))
        self.setPopup(self.list_view)
        self.list_view.installEventFilter(self)
        self.setWidget(self.editor)
        self.editor.installEventFilter(self)
        self.activated[QModelIndex].connect(self.open_result)
        self.editor.textEdited.connect(self.suggest)

    def set_colors(self, colors):
        self.popup().setStyleSheet(f"""
            QListView {{
                background: {colors["toolbar_top"]};
                color: {colors["foreground"]};
                border: 1px solid {colors["divider"]};
                border-top: 0;
                border-bottom-left-radius: 8px;
                border-bottom-right-radius: 8px;
                font-size: 14px;
                padding: 2px;
                outline: none;
            }}
            QListView::item {{ padding: 4px 8px; border-radius: 4px; }}
            QListView::item:selected {{ background: {colors["pressed"]}; }}
        """)

    def add_result(self, icon, text, action, value):
        item = QStandardItem(self.window.toolbar_icon(icon), text)
        item.setSizeHint(QSize(0, 29))
        item.setData((action, value), Qt.ItemDataRole.UserRole)
        self.results.appendRow(item)

    def suggest(self, typed):
        typed = typed.strip()
        self.results.clear()
        if not typed:
            self.popup().hide()
            return
        url = self.window.resolve_entry(typed)
        search = url.host() == "duckduckgo.com" and QUrlQuery(url).queryItemValue("q") == typed
        self.add_result("search" if search else "default_tab",
                        f"{typed}  ·  {'Im Web suchen' if search else 'Adresse öffnen'}",
                        "input", typed)
        match = typed.casefold()
        bar = self.window.tab_bar
        for index in range(bar.count()):
            if self.results.rowCount() == 7:
                break
            tab = bar.tabData(index)
            url = web_url(tab.view)
            title = tab.view.title()
            if url and match in f"{title} {url}".casefold():
                action = "link" if self.window.right_navigation else "tab"
                label = "Rechts öffnen" if self.window.right_navigation else "Zum Tab wechseln"
                value = url if self.window.right_navigation else index
                self.add_result("default_tab", f"{title or url}  ·  {label}", action, value)
        for link in self.window.workspace.state["links"]:
            if self.results.rowCount() == 7:
                break
            if match in f'{link["title"]} {link["url"]}'.casefold():
                self.add_result("copy_link", f'{link["title"]}  ·  Gespeicherter Link', "link", link["url"])
        field = self.window.address_field
        self.complete(QRect(self.editor.mapFrom(field, QPoint()), field.size()))

    def eventFilter(self, watched, event):
        if watched is self.list_view and event.type() in (QEvent.Type.Show, QEvent.Type.Hide):
            self.window.set_address_field_state("suggestionsOpen", event.type() == QEvent.Type.Show)
        if watched is self.editor and event.type() == QEvent.Type.KeyPress and self.popup().isVisible():
            if event.key() == Qt.Key.Key_Escape:
                self.popup().hide()
                return True
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                index = self.popup().currentIndex()
                self.popup().hide()
                if index.isValid():
                    self.open_result(index)
                    return True
        return super().eventFilter(watched, event)

    def open_result(self, index):
        result = index.data(Qt.ItemDataRole.UserRole)
        if result is None:
            return
        self.popup().hide()
        action, value = result
        if action == "tab":
            self.window.tab_bar.setCurrentIndex(value)
            self.window.sync_address()
            self.window.pages.currentWidget().focus_content()
        elif self.window.right_navigation:
            if action == "link":
                self.window.workspace.open_split(value)
            else:
                self.window.workspace.split.navigate_text(value)
        elif action == "link":
            self.window.open_url(QUrl(value))
        else:
            self.window.navigate_text(value)
