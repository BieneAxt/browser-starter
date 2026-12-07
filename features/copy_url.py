from PySide6.QtWidgets import QApplication


def install(window):
    def copy_current_url():
        url = window.displayed_url(window.navigation_view())
        if not url.isEmpty():
            QApplication.clipboard().setText(url.toString())
            window.statusBar().showMessage("Adresse kopiert", 2000)

    window.add_toolbar_action("copy_link", "Adresse der aktiven Ansicht kopieren", copy_current_url)
