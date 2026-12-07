# Browser Starter

Ein kleines Browser-Grundgerüst für Windows mit Python und PySide6. Qt WebEngine rendert Webseiten mit Chromium. Die Python-Dateien steuern die Oberfläche und die Browserfunktionen.

## In PowerShell starten

Im Ordner `browser-starter` mit Python 3.10 oder neuer ausführen:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

Nach der Installation reicht die letzte Zeile zum Starten. Mit **Strg+L** springst du in die Adressleiste. **Strg+T** öffnet einen Tab und **Strg+W** schließt ihn. Suchbegriffe gehen an DuckDuckGo.

Beim Start und in neuen Tabs ist die mittige Suche direkt bereit zum Tippen. Sie nimmt Suchbegriffe und Webadressen an. Mit **Enter** oder dem Lupen-Symbol öffnest du das Ergebnis im gleichen Tab.

Über den Stift oben rechts kannst du ein lokales Hintergrundbild für die Startseite auswählen. Die Auswahl wird für neue Tabs und den nächsten Start gespeichert. Über dasselbe Menü kommst du zum Theme-Hintergrund zurück.

## Icon-Farbe ändern

Das Paletten-Symbol rechts in der Leiste öffnet die Farbauswahl. Weiß (`#ffffff`) ist die Standardfarbe. Die Icons zeigen jede Änderung sofort in der Vorschau. **OK** übernimmt und speichert die Farbe. **Abbrechen** stellt die vorherige Farbe wieder her. Theme-Code kann eine feste Farbe mit `window.set_icon_color(QColor("#729bff"))` übernehmen.

## Browser-Design wechseln

Das Symbol mit den gestapelten Ebenen öffnet die Auswahl für **Graphit**, **Liquid** und **Fokusmodus**. Graphit und Liquid werden gespeichert. Der Fokusmodus blendet die Leiste und die Tabs bis zum Umschalten aus. Mit **Strg+Umschalt+F** schaltest du ihn ein oder aus. **Strg+L** zeigt die Leiste ebenfalls wieder an und springt in die Adressleiste. Die gewählte Icon-Farbe gilt in beiden Designs.

## Workspaces

- Über **Workspaces** rechts neben den Tabs kannst du Arbeitsbereiche erstellen, umbenennen und wechseln. Das X daneben verlässt den aktiven Workspace und bringt dich zu deinen normalen Tabs zurück. Beim Neustart stellt der Browser offene Webadressen, Tab-Reihenfolge, angepinnte Tabs und den aktiven Tab pro Workspace wieder her.
- Per Rechtsklick auf einen Tab kannst du ihn anpinnen, als Workspace-Link speichern oder rechts im Split View öffnen.
- Das Notiz-Symbol öffnet die Notizen und die einklappbaren Links zum aktuellen Workspace. Mit **+** speicherst du die aktuelle Seite. Auf der Startseite erscheinen bis zu drei Links. Notizen stehen in der Seitenleiste.
- Das Split-Symbol öffnet rechts eine Tab-Auswahl und teilt den verfügbaren Platz zunächst mittig. Klicke eine Vorschau oder ziehe sie in die markierte Fläche. Die gemeinsame Adressleiste bearbeitet die aktive Seite. Ein Klick auf die kleine zweite Adresse wechselt die Seite. Zurück, Vor und Neuladen steuern ebenfalls die aktive Seite. Beide Hälften teilen sich die Breite eines normalen Tabs. Das rechte X schließt die rechte Seite. Das linke X lässt die rechte Seite als normalen Tab weiterlaufen. Pro Workspace ist ein Doppel-Tab möglich.
- Das Raster-Symbol öffnet eine Übersicht der Tabs aller Workspaces. Klicke eine Karte zum Wechseln oder ziehe sie in die markierte Fläche für die rechte Ansicht. Vorschaubilder stammen aus bereits angezeigten Tabs und bleiben für die Sitzung im Speicher.

Über das Zahnrad öffnest du **Darstellung** mit Design- und Farbvorschau. Graphit und Liquid sind jeweils in **Hell** und **Dunkel** verfügbar. **Übernehmen** speichert die Auswahl. Über das Ebenen-Symbol kannst du den Modus auch direkt umschalten. Die obere Adressleiste zeigt beim Tippen passende offene Tabs, gespeicherte Links und eine Websuche oder die eingegebene Adresse als Direktaktion.

## Eigene Funktionen einbauen

1. Leg eine Python-Datei in `features/` an, zum Beispiel `mein_feature.py`.
2. Definiere darin `install(window)`. Über `window.toolbar` kannst du einen Button hinzufügen. `window.current_view()` liefert den gerade ausgewählten Tab und `window.add_tab()` öffnet einen neuen.
3. Importiere die Funktion in `features/__init__.py` und rufe sie in `install_features(window)` auf.

`features/copy_url.py` zeigt das am Button **Link kopieren**. Zum Entfernen löschst du seinen Import und Aufruf in `features/__init__.py`. Die Grundfunktionen wie Tabs, Navigation und Adressleiste findest du in `browser.py`.

Für neue Toolbar-Icons speicherst du ein SVG in `assets/icons/`. Setze die einfärbbaren Flächen oder Linien auf `fill="currentColor"` oder `stroke="currentColor"`. Binde das Icon mit `window.add_toolbar_action("dateiname", "Tooltip", funktion)` ein. Der Dateiname wird ohne `.svg` angegeben.

Der eigene Projektcode steht unter der MIT-Lizenz. Für mitgelieferte Abhängigkeiten gelten deren jeweilige Lizenzen. [Qt WebEngine Licensing](https://doc.qt.io/qtforpython-6/overviews/qtwebengine-licensing.html)

## Lokale Browserdaten

Unter Windows speichert die App über Qt-Einstellungen Workspace-Namen, Notizen, gespeicherte Links, offene Adressen, das gewählte Design und den Pfad zu einem eigenen Hintergrundbild im lokalen Benutzerprofil. Vorschaubilder für die Tab-Übersicht bleiben während der Sitzung im Arbeitsspeicher. Bei einer Websuche erhält DuckDuckGo den eingegebenen Suchbegriff.
