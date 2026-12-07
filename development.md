# Development

## Voraussetzungen

- Python 3 (tkinter ist enthalten)
- PyInstaller: `python -m pip install pyinstaller`

## Starten (ohne Build)

```powershell
python linecounter.py
```

## Neue .exe bauen

Im Projektordner ausführen:

```powershell
python -m PyInstaller --noconfirm --onefile --windowed --icon icon.ico --add-data "icon.ico;." --name LineCounter linecounter.py
```

Das Ergebnis liegt in `dist\LineCounter.exe`. Diese Datei läuft ohne installiertes Python und kann direkt weitergegeben werden.

`--icon` setzt das Symbol der .exe im Explorer, `--add-data` packt es für das Fenster-Icon mit ein.

Die Ordner `build\` und die Datei `LineCounter.spec` sind Zwischenergebnisse und können gelöscht werden.

## Icon ändern

`make_icon.py` zeichnet `icon.ico` (benötigt `python -m pip install pillow`). Nach Anpassungen `python make_icon.py` ausführen und die .exe neu bauen.

## Hinweise

- Die .exe ist unsigniert, daher kann Windows SmartScreen oder ein Virenscanner beim ersten Start warnen.
- Die .exe läuft nur unter Windows und in der Bit-Variante (64 Bit), mit der gebaut wurde.
