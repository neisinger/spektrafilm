# FILMLAB Kennlinienlabor: Quick Start

## 1. Docker starten

```bash
docker compose up -d
```

Warten Sie, bis beide Container hochgefahren sind:
```bash
docker ps | grep spektrafilm
```

Die GUI ist verfügbar unter: **http://localhost:8091**

---

## 2. Zum Labor navigieren

1. Öffnen Sie http://localhost:8091 im Browser
2. Oben im Menü: Klick auf **02 Kennlinienlabor**
3. Sie sehen 4 Tabs:
   - **01 Bestehende Profile** – Profile aus dem Katalog anschauen
   - **02 PDF-Import** – Datenblätter hochladen
   - **03 Kurven-Editor** – Interaktive Bearbeitung
   - **04 Verwalten** – Gespeicherte Profile

---

## 3. Erstes Profil erstellen (ohne PDF)

**Tab 3: Kurven-Editor**

1. Geben Sie ein:
   - **Filmname**: `Test Film`
   - **ISO**: `100`
   - **Filmtyp**: `bw`
   - **Entwickler**: `D-76` (optional)

2. Fügen Sie CSV-Daten ein:
   ```csv
   log_h,density
   0,0.1
   1,0.5
   2,1.0
   3,1.5
   4,1.8
   ```

3. Klick **CSV Parse** – Punkte erscheinen in der Grafik

4. Klick **Kalibrieren** – Profil wird kalibriert

5. Klick **Profil speichern?** – Im Dialog "Ja"

---

## 4. Profil anschauen

**Tab 1: Bestehende Profile**

1. Wählen Sie das gerade erstellte Profil aus der Dropdown
2. Dichtekurve wird als orange Linie angezeigt
3. Achsen zeigen log-Belichtung (X) und Dichte (Y)

---

## 5. API testen (curl)

### Status
```bash
curl http://localhost:8091/api/lab/status | jq
```

### Profil kalibrieren
```bash
curl -X POST http://localhost:8091/api/lab/calibrate \
  -H "Content-Type: application/json" \
  -d '{
    "film_name": "Ilford HP5 Plus",
    "iso": 400,
    "film_type": "bw",
    "points": [[0, 0.08], [1, 0.3], [2, 1.0], [3, 1.6], [4, 2.0]],
    "metadata": {"developer": "ILFOTEC HC 1+31"}
  }' | jq
```

### Profile listen
```bash
curl http://localhost:8091/api/lab/profiles | jq
```

---

## 6. Tipps & Tricks

### CSV-Format
Braucht mindestens 2 Spalten:
- **log_h**: log-Belichtung (z.B. 0, 0.5, 1, 1.5, ...)
- **density**: Dichte (z.B. 0.1, 0.3, 1.0, 1.8)

Trennzeichen: **Komma** (`,`)  
Dezimalzeichen: **Punkt** (`.`)

### Interaktive Kurvenbearbeitung
- **Klick in die Grafik**: Punkt hinzufügen
- **Rechtsklick auf Punkt**: Punkt löschen
- **Punkte sind sortiert** nach log_h (automatisch)

### Kalibrierungsergebnis
Nach "Kalibrieren" sehen Sie:
- **RMSE ≤ 0.03 D**: Sehr gut
- **RMSE 0.03–0.05 D**: Gut
- **RMSE > 0.05 D**: Prüfen Sie die Eingabepunkte

---

## 7. Troubleshooting

| Problem | Lösung |
|---------|--------|
| "Port 8091 schon in Verwendung" | `docker compose down` then `docker compose up -d` |
| Tab "Kennlinienlabor" ist grau | Warten Sie, bis der Container vollständig startete (~3 Sek.) |
| CSV-Punkte importieren nicht | Prüfen Sie Format: `log_h,density` Header + Komma + Punkt |
| Profil speichert nicht | Logs prüfen: `docker logs spektrafilm-gui-1 \| tail -20` |

---

## 8. Nächste Schritte

- **PDF-Import**: Ein Datenblatt hochladen (Tab 2)
- **Feinabstimmung**: Punkte im Editor manuell anpassen
- **Vergleich**: Mehrere Profile hintereinander anschauen
- **Katalog**: Profile später in Hauptkatalog importieren

---

**Viel Erfolg!** 🎞️
