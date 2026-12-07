from PySide6.QtGui import QColor


CHROME_STYLE = """
    QToolBar {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {toolbar_top}, stop:1 {toolbar_bottom});
        border: none;
        border-bottom: 1px solid {divider};
        padding: 5px 8px;
        spacing: 4px;
    }}
    QToolBar QToolButton {{
        border: 1px solid transparent;
        border-radius: {button_radius}px;
        min-width: 28px;
        min-height: 28px;
    }}
    QToolButton:hover {{ background: {hover}; }}
    QToolButton:focus {{ border-color: {accent}; }}
    QToolButton:pressed {{ background: {pressed}; }}
    QToolBar QToolButton:checked {{ background: {pressed}; }}
    QToolBar QToolButton#splitToggle:checked {{
        background: {pressed};
        border-color: {divider};
    }}
    QLineEdit {{
        background: {address};
        color: {foreground};
        placeholder-text-color: {muted};
        border: 1px solid {divider};
        border-radius: 17px;
        min-height: 34px;
        padding: 0 16px;
        font-size: 15px;
    }}
    QLineEdit:focus {{ border-color: {accent}; }}
    QWidget#addressField {{
        background: {address};
        border: 2px solid {divider};
        border-radius: 17px;
    }}
    QWidget#addressField[editing="true"] {{ border-color: {accent}; }}
    QWidget#addressField[suggestionsOpen="true"] {{
        border-bottom-left-radius: 0;
        border-bottom-right-radius: 0;
    }}
    QLineEdit#browserAddress {{
        background: transparent;
        border: none;
        min-height: 34px;
        padding: 0 12px;
    }}
    QToolBar QToolButton#otherAddress {{
        color: {muted};
        background: transparent;
        border: none;
        border-left: 1px solid {divider};
        border-radius: 0;
        min-height: 23px;
        padding: 0 6px 0 10px;
    }}
    QToolBar QToolButton#otherAddress:hover {{ color: {foreground}; }}
    QWidget#tabHome {{ background: {home}; }}
    QLineEdit#homeSearch {{
        min-height: 54px;
        border-radius: 28px;
        padding: 0 20px;
        font-size: 18px;
    }}
    QToolButton#homeSearchButton {{ border-radius: 12px; }}
    QToolButton#backgroundButton {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 12px;
        outline: none;
    }}
    QToolButton#backgroundButton:hover {{ background: rgba(165, 186, 233, 55); }}
    QToolButton#backgroundButton:pressed {{ background: rgba(165, 186, 233, 90); }}
    QToolButton#backgroundButton:focus {{ border-color: transparent; }}
    QToolButton#tabCloseButton, QToolButton#tabAddButton {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 6px;
    }}
    QToolButton#tabCloseButton:hover, QToolButton#tabAddButton:hover {{ background: {hover}; }}
    QToolButton#tabCloseButton:focus, QToolButton#tabAddButton:focus {{ border-color: {accent}; }}
    QToolButton#workspaceButton {{
        background: transparent;
        color: {foreground};
        border: 1px solid transparent;
        border-radius: 7px;
        padding: 2px 6px;
    }}
    QToolButton#workspaceButton:hover {{ background: {hover}; }}
    QWidget#workspaceSidebar QLabel#workspaceSectionTitle {{ font-size: 15px; font-weight: 600; }}
    QSplitter::handle {{ background: {tab_strip}; }}
    QSplitter::handle:hover {{ background: {accent}; }}
    QDialog#tabOverview, QWidget#tabOverviewPanel, QWidget#tabOverviewContent, QDialog#browserSettings {{
        background: {tab_strip};
        color: {foreground};
    }}
    QWidget#tabOverviewPanel QLabel, QDialog#browserSettings QLabel {{ color: {foreground}; }}
    QScrollArea#tabOverviewScroll {{ border: none; }}
    QLabel#tabSplitDrop {{
        border: 1px dashed {accent};
        border-radius: 8px;
        padding: 9px;
    }}
    QLabel#splitTabDrop {{
        border-bottom: 1px solid {divider};
        padding: 9px;
    }}
    QToolButton#tabPreviewCard {{
        background: {toolbar_top};
        color: {foreground};
        border: 1px solid {divider};
        border-radius: 10px;
        padding: 5px;
    }}
    QToolButton#tabPreviewCard:hover, QToolButton#tabPreviewCard:focus {{ border-color: {accent}; }}
    QListWidget#settingsCategories {{
        background: {toolbar_top};
        color: {foreground};
        border: 0;
        border-radius: 8px;
        padding: 4px;
    }}
    QListWidget#settingsCategories::item {{ padding: 8px; border-radius: 5px; }}
    QListWidget#settingsCategories::item:selected {{ background: {pressed}; }}
    QLabel#settingsTitle {{ font-size: 21px; font-weight: 600; }}
    QWidget#workspaceSidebar, QWidget#workspaceSplit {{ background: {tab_strip}; }}
    QWidget#workspaceSidebar QLabel {{ color: {foreground}; }}
    QWidget#workspaceSidebar QPlainTextEdit, QWidget#workspaceSidebar QListWidget {{
        background: {address};
        color: {foreground};
        border: 1px solid {divider};
        border-radius: 7px;
        padding: 5px;
        selection-background-color: {pressed};
    }}
    QWidget#workspaceSidebar QToolButton, QWidget#workspaceHome QToolButton {{
        color: {foreground};
        background: {address};
        border: 1px solid {divider};
        border-radius: 7px;
        padding: 4px 8px;
    }}
    QWidget#workspaceSidebar QToolButton:hover, QWidget#workspaceHome QToolButton:hover {{
        background: {pressed};
    }}
    QWidget#browserChrome {{ background: {tab_strip}; }}
    QTabBar {{
        background: {tab_strip};
        qproperty-elideMode: ElideRight;
        font-size: 15px;
    }}
    QTabBar::tab {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {tab}, stop:0.65 {tab}, stop:1 {toolbar_top});
        color: transparent;
        border: none;
        border-top-left-radius: {tab_radius}px;
        border-top-right-radius: {tab_radius}px;
        padding: 0 3px;
        margin-right: 3px;
        margin-top: 5px;
    }}
    QTabBar::tab:hover {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 {hover}, stop:0.65 {hover}, stop:1 {toolbar_top});
    }}
    QTabBar::tab:selected {{
        background: transparent;
        margin-top: 0;
    }}
    QMenu#themeMenu, QMenu#backgroundMenu, QMenu#workspaceMenu {{
        background: {menu};
        color: {foreground};
        border: 1px solid {divider};
        border-radius: {button_radius}px;
        padding: 5px;
    }}
    QMenu#themeMenu::item, QMenu#backgroundMenu::item, QMenu#workspaceMenu::item {{
        border-radius: {button_radius}px;
        padding: 6px 12px 6px 25px;
    }}
    QMenu#themeMenu::item:selected, QMenu#backgroundMenu::item:selected,
    QMenu#workspaceMenu::item:selected {{ background: {pressed}; }}
    QToolTip {{
        background-color: {menu};
        color: {foreground};
        border: 1px solid {divider};
        padding: 4px 7px;
    }}
"""

THEMES = {
    "Graphit": {
        "toolbar_top": "#333a48",
        "toolbar_bottom": "#2e3541",
        "divider": "#65728b",
        "accent": "#9bb6ff",
        "address": "#202633",
        "hover": "#3c4659",
        "pressed": "#495a75",
        "tab_strip": "#171b23",
        "tab": "#272e3b",
        "menu": "#252831",
        "home": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #242832, stop:1 #191c24)",
        "button_radius": 6,
        "tab_radius": 5,
    },
    "Liquid": {
        "toolbar_top": "#485876",
        "toolbar_bottom": "#34445f",
        "divider": "#7489b1",
        "accent": "#b2cbff",
        "address": "#27354d",
        "hover": "rgba(174, 193, 244, 69)",
        "pressed": "rgba(114, 139, 195, 210)",
        "tab_strip": "#20283a",
        "tab": "rgba(122, 150, 203, 59)",
        "menu": "rgba(41, 52, 76, 232)",
        "home": "qradialgradient(cx:0.5, cy:0.4, radius:0.8, stop:0 #364561, stop:1 #1d2434)",
        "button_radius": 10,
        "tab_radius": 10,
    },
}

ACCENTS = {
    "standard": ("Standard", ""),
    "steel": ("Stahlgrau", "#a9b5c8"),
    "ocean": ("Ozeanblau", "#74aaed"),
    "mint": ("Mint", "#72c8ae"),
    "amber": ("Bernstein", "#edb175"),
    "rose": ("Rosé", "#ed96aa"),
    "violet": ("Violett", "#bb9bf1"),
}

MODES = {"dark": "Dunkel", "light": "Hell"}

LIGHT_THEMES = {
    "Graphit": {
        "toolbar_top": "#ffffff",
        "toolbar_bottom": "#f5f7fb",
        "divider": "#9ba9bd",
        "accent": "#365ca8",
        "address": "#edf1f7",
        "hover": "#e1e8f4",
        "pressed": "#c7d7f0",
        "tab_strip": "#d9e1eb",
        "tab": "#e9eef5",
        "menu": "#ffffff",
        "home": "qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #f7f9fd, stop:1 #e7edf7)",
    },
    "Liquid": {
        "toolbar_top": "#f8fbff",
        "toolbar_bottom": "#e0eaf8",
        "divider": "#8fa4c4",
        "accent": "#3e5fb0",
        "address": "#ffffff",
        "hover": "#dae6fa",
        "pressed": "#c9dbf8",
        "tab_strip": "#d1def1",
        "tab": "#e7f0fc",
        "menu": "#f7faff",
        "home": "qradialgradient(cx:0.5, cy:0.4, radius:0.8, stop:0 #fafdff, stop:1 #dae7f8)",
    },
}


def theme_colors(theme, accent, mode="dark"):
    colors = THEMES[theme].copy()
    if mode == "light":
        colors.update(LIGHT_THEMES[theme], foreground="#1c2a43", muted="#4e607d")
    else:
        colors.update(foreground="#f0f2f7", muted="#c8cfdf")
    value = ACCENTS.get(accent, ACCENTS["standard"])[1]
    if not value:
        return colors
    tint = QColor(value)
    colors["accent"] = tint.darker(165).name() if mode == "light" else value
    for key, weight in (("toolbar_top", .19), ("toolbar_bottom", .12), ("tab_strip", .10),
                        ("tab", .15), ("address", .10), ("pressed", .22)):
        base = QColor(colors[key])
        if not base.isValid():
            base = QColor(colors["toolbar_bottom"])
        rgb = [round(a * (1 - weight) + b * weight)
               for a, b in zip(base.getRgb()[:3], tint.getRgb()[:3])]
        colors[key] = QColor(*rgb).name()
    return colors
