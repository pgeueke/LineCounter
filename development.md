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
python -m PyInstaller --noconfirm --onefile --windowed --name LineCounter linecounter.py
```

Das Ergebnis liegt in `dist\LineCounter.exe`. Diese Datei läuft ohne installiertes Python und kann direkt weitergegeben werden.

Die Ordner `build\` und die Datei `LineCounter.spec` sind Zwischenergebnisse und können gelöscht werden.

## Hinweise

- Die .exe ist unsigniert, daher kann Windows SmartScreen oder ein Virenscanner beim ersten Start warnen.
- Die .exe läuft nur unter Windows und in der Bit-Variante (64 Bit), mit der gebaut wurde.
