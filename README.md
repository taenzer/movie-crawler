# movie-crawler

## Nutzung der App
1. Die aktuellste Version des Tools herunterladen: https://github.com/taenzer/movie-crawler/releases
2. .exe Datei ausführen (Windows Defender Warnungen ignorieren)
3. API Key eingeben
4. Crawler nutzen

In dem Verzeichnis in dem die .exe Datei liegt wird ein Ordner `data` erstellt. In diesem können die Daten gefunden werden.

## API Key (TMDB)

- Beim ersten Start fragt die App nach dem TMDB **Read Access Token (v4)**.
- Der Key wird anschließend lokal im Benutzerprofil gespeichert (Windows typischerweise unter `%APPDATA%\movie-crawler\config.json`).
- Optional (für Entwicklung) kann der Key weiterhin über Umgebungsvariablen gesetzt werden:
  - `TMDB_API_KEY` (bevorzugt)
  - `API_KEY` (legacy)
  - Eine `.env` Datei wird, falls vorhanden, ebenfalls geladen.

## Build als Windows EXE (PyInstaller)

### 1) Abhängigkeiten installieren

```powershell
pip install -r requirements.txt
pip install pyinstaller
```

### 2) Build

**Console-EXE (empfohlen, da Eingaben nötig sind):**

```powershell
pyinstaller --onefile --name movie-crawler --collect-all prompt_toolkit main.py
```

Das Ergebnis liegt dann unter `dist\movie-crawler.exe`.