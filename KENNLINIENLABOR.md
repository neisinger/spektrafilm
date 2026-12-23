# Kennlinienlabor (Characteristic Curve Laboratory)

## Überblick

Das Kennlinienlabor ist ein integriertes Feature im FILMLAB-GUI, das es Benutzern ermöglicht:

- **Bestehende Profile ansehen** – Filmprofile aus dem Katalog mit Densitätskurven-Visualisierung
- **PDF-Datenblätter importieren** – Automatische oder manuelle Extraktion von Kennlinien aus Herstellerdatenblättern
- **Kurven interaktiv bearbeiten** – Punkte hinzufügen/löschen, CSV-Import/Export
- **Profile kalibrieren** – Automatische Kalibrierung gegen die FILMLAB-Engine mit RMSE- und Abweichungsmetriken
- **Profile verwalten** – Speichern, in Katalog importieren, löschen

## Navigation

Im FILMLAB-GUI unter **02 Kennlinienlabor** (im Navigationsmenü oben).

Das Labor hat 4 Tabs:

### Tab 1: Bestehende Profile
- Lädt verfügbare Filme/Papiere aus dem Katalog
- Zeigt Dichtekennlinie als SVG-Graph an
- **Achsen**: 
  - X: log-Belichtung (log H)
  - Y: Dichte (D, 0-2+)
  - Kurve: orange Linie

### Tab 2: PDF-Import
- Datei-Upload für Hersteller-Datenblätter (PDF)
- Automatische Extraktion (fallback: manuelle CSV-Eingabe im Editor)
- Extracted curves können direkt in Tab 3 importiert werden

### Tab 3: Kurven-Editor
- **Interaktive SVG-Kurvenbearbeitung**:
  - **Klick**: Punkt hinzufügen
  - **Rechtsklick**: Punkt löschen
- **CSV-Import**: Daten aus Text-Datei einfügen (`log_h,density` Format)
- **CSV-Export**: Aktuelle Kurve als CSV herunterladen
- **Filmparameter** (Filmname, ISO, Filmtyp, Entwickler, etc.)
- **Kalibrierung**: Führt Profil durch Kalibrierprozess gegen die Engine
  - RMSE und maximale Abweichung werden berechnet
  - Profil kann direkt nach erfolgreicher Kalibrierung gespeichert werden

### Tab 4: Verwalten
- Listet alle gespeicherten Lab-Profile auf
- Zeigt Kalibriermetriken (RMSE) an
- **Löschen**: Entfernt Profil aus Lab-Speicher
- **Importieren in Katalog**: Profile können in den Hauptkatalog übertragen werden (erfordert Renderer-Verbindung)

## API-Endpunkte

### `GET /api/lab/status`
Zeigt Lab-Status und Profilzahl an.

```bash
curl http://localhost:8091/api/lab/status
```

Response:
```json
{
  "ready": true,
  "profile_count": 3,
  "storage_path": "/exchange/lab"
}
```

---

### `GET /api/lab/profiles`
Listet alle gespeicherten Lab-Profile auf.

```bash
curl http://localhost:8091/api/lab/profiles
```

Response:
```json
{
  "profiles": [
    {
      "id": "ilford_hp5_plus",
      "name": "Ilford HP5 Plus",
      "iso": 400,
      "mode": "bw",
      "calibration": {
        "curves": [...],
        "rmse": 0.02,
        "max_deviation": 0.05
      }
    }
  ]
}
```

---

### `POST /api/lab/extract`
Lädt PDF hoch und extrahiert Kennlinien (Multipart-Upload).

```bash
curl -F "pdf=@datasheet.pdf" http://localhost:8091/api/lab/extract
```

Response (bei Erfolg):
```json
{
  "success": true,
  "message": "Extracted 1 curve(s) from PDF",
  "curves": [
    {
      "channel": "bw",
      "metadata": {
        "film_name": "Ilford HP5 Plus",
        "iso": 400
      },
      "points": [[0, 0.08], [1, 0.3], [2, 1.0], ...]
    }
  ],
  "upload_id": "abc123..."
}
```

**Fallback** (wenn automatische Extraktion nicht verfügbar):
```json
{
  "success": false,
  "message": "Automatic extraction not ready; please import curves manually",
  "details": "No module named 'spektrafilm_lab'",
  "upload_id": "...",
  "manual_import": {
    "instructions": "1. View the PDF, 2. Create curve manually with points, 3. Save profile"
  }
}
```

---

### `POST /api/lab/calibrate`
Kalibriert ein Profil gegen die FILMLAB-Engine.

```bash
curl -X POST http://localhost:8091/api/lab/calibrate \
  -H "Content-Type: application/json" \
  -d '{
    "film_name": "Ilford HP5 Plus",
    "iso": 400,
    "film_type": "bw",
    "points": [[0, 0.08], [1, 0.3], [2, 1.0], [3, 1.6], [4, 2.0]],
    "metadata": {"developer": "ILFOTEC HC 1+31"}
  }'
```

Request-Schema:
- `film_name` (string): Name des Films
- `iso` (int): ISO-Empfindlichkeit
- `film_type` (string): `"bw"`, `"color_negative"`, `"color_slide"`, etc.
- `points` (array): `[[log_h, density], ...]` Kurvenpunkte (mindestens 3)
- `metadata` (object, optional): `{developer, temperature, agitation, ...}`

Response:
```json
{
  "success": true,
  "profile": {
    "id": "ilford_hp5_plus",
    "name": "Ilford HP5 Plus",
    "iso": 400,
    "mode": "bw",
    "calibration": {
      "curves": [...],
      "rmse": 0.02,
      "max_deviation": 0.05,
      "points_tested": 5,
      "source": "datenblatt",
      "process": "auto_calibration"
    },
    "emulsion": {
      "size_classes": [0.3, 0.6, 1.0, 1.5],
      "sensitivity": [1.0, 2.0, 1.5, 0.8],
      "photon_threshold": 2.5,
      "total_optical_coverage": 0.8,
      "grain_optical_depth": 0.2,
      "gamma": 0.48
    },
    "provenance": {
      "curves": "datenblatt",
      "emulsion": "geschätzt"
    }
  },
  "calibration_report": {
    "success": true,
    "rmse_density": 0.02,
    "max_deviation_density": 0.05,
    "points_tested": 5,
    "unsertainty_estimate": "±0.03 D",
    "suggestions": [
      "Manual engine calibration recommended for production use"
    ]
  }
}
```

---

### `POST /api/lab/save-profile`
Speichert ein kalibriertes Profil in der Lab-Datenbank.

```bash
curl -X POST http://localhost:8091/api/lab/save-profile \
  -H "Content-Type: application/json" \
  -d '<profile JSON>'
```

Response:
```json
{
  "success": true,
  "profile_id": "ilford_hp5_plus",
  "message": "Profile 'Ilford HP5 Plus' saved"
}
```

---

## Workflow-Beispiel

### Szenario: Neues Ilford HP5 Plus Profil erstellen

1. **PDF-Datenblatt hochladen** (Tab 2)
   - Klick auf "PDF wählen" → `hp5_plus_datasheet.pdf` auswählen
   - Klick "Extrahieren" → Automatische oder manuelle Extraktion

2. **Kurve bearbeiten** (Tab 3)
   - Importierte Punkte aus Tab 2 erscheinen automatisch
   - Oder manuell CSV einfügen:
     ```
     log_h,density
     0,0.08
     0.5,0.15
     1,0.3
     1.5,0.6
     2,0.95
     2.5,1.3
     3,1.6
     3.5,1.85
     4,2.0
     ```
   - Optional: Punkte in der SVG-Grafik hinzufügen/entfernen

3. **Profil-Metadaten eingeben**
   - Filmname: `Ilford HP5 Plus`
   - ISO: `400`
   - Filmtyp: `bw`
   - Entwickler: `ILFOTEC HC 1+31`

4. **Kalibrieren**
   - Klick "Kalibrieren"
   - Wartet auf Kalibrierungsergebnis
   - Zeigt RMSE und max. Abweichung an
   - Bestätigt "Profil speichern?"

5. **Verwalten** (Tab 4)
   - Profil erscheint in der Liste
   - Kann gelöscht oder in Hauptkatalog importiert werden

---

## Datei-Speicherung

- **Lab-Profile**: `/exchange/lab/profiles.json` (im Docker-Volume `spektrafilm_exchange`)
- **PDF-Uploads**: `/exchange/lab/uploads/<upload_id>/<filename>` (temporär)

---

## Anforderungen (MVP-Status)

| Feature | Status | Details |
|---------|--------|---------|
| Frontend UI (4 Tabs) | ✓ | HTML + JavaScript |
| Backend API | ✓ | FastAPI Endpoints |
| Profil-Speicherung | ✓ | JSON-basiert |
| Kurvenbearbeitung | ✓ | Interaktive SVG |
| CSV-Import/Export | ✓ | Standard Format |
| Kalibrierung | ✓ | Platzhalter (kann mit Engine verlinkt werden) |
| PDF-Auto-Extraktion | ⚠️ | Fallback auf manuelle Eingabe |
| Engine-Integration | 🔧 | Erfordert Kommunikation mit Renderer |
| RMS-Körnung | 🔧 | Optional für spätere Phasen |

---

## Erweiterungen (Zukünftig)

1. **Echte PDF-Extraktion**: OCR + Achsen-Kalibrierung für automatische Kurvengenerierung
2. **Engine-Echokalibrierung**: Kommunikation mit Renderer für Tests am echten Modell
3. **Datenblattverwaltung**: Speicherung der Original-PDFs mit Metadaten
4. **Körnung-Kalibrierung**: RMS-Körnigkeit aus Datenblatt gegen Engine anpassen
5. **Profil-Vergleich**: Mehrere Profile übereinander vergleichen
6. **Export-Optionen**: JSON, CSV, Spektrafilm-Package-Format

---

## Troubleshooting

### "Automatic extraction not ready"
- Der `spektrafilm_lab`-Modul fehlt oder ist nicht installiert.
- **Workaround**: Nutzen Sie manuellen CSV-Import im Editor (Tab 3).

### Profile speichert nicht
- Prüfen Sie die Docker-Logs: `docker logs spektrafilm-gui-1`
- Stellen Sie sicher, dass `/exchange` volume beschreibbar ist.
- **Fix**: Volume-Berechtigungen prüfen: `docker exec spektrafilm-gui-1 ls -la /exchange/lab`

### Kalibrierung zeigt unrealistische RMSE
- Der aktuelle Kalibrator ist ein Platzhalter (vereinfachte Gamma-Schätzung).
- **TODO**: Mit echtem Engine-Modell verlinken.

---

## Siehe auch

- [spektrafilm_lab/calibrator.py](/workspaces/spektrafilm/src/spektrafilm_lab/calibrator.py)
- [spektrafilm_lab/pdf_parser.py](/workspaces/spektrafilm/src/spektrafilm_lab/pdf_parser.py)
- [docker/gui.py](/workspaces/spektrafilm/docker/gui.py) (API-Endpoints)
- [docker/index.html](/workspaces/spektrafilm/docker/index.html) (Frontend)
