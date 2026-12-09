# Preisfeiertage – Autohaus Meisner

Erster lauffähiger Entwurf: öffentliche Landingpage + passwortgeschütztes Backend. Die fertigen Karten werden als JPG, PNG oder WebP hochgeladen. Fahrzeugname und optionaler direkter Inserat-Link sind separate Felder. Online-Karten erscheinen im Karussell, zurückgehaltene und verkaufte Karten nicht. Die Karten sind antippbar und lassen sich vergrößern. Die Verwaltung bietet auch einen ZIP-Backup-Export.

## Docker lokal starten

1. `.env.example` als `.env` kopieren. Ein individuelles langes Admin-Passwort und einen zufälligen `SESSION_SECRET` setzen (z. B. `openssl rand -hex 32`).
2. Für die optische Vorschau optional `DEMO_MODE=1` setzen. Die aus dem PDF extrahierte Beispielkarte erscheint nur, wenn keine aktiven Karten existieren, und ist als Beispiel gekennzeichnet. Vor Veröffentlichung `DEMO_MODE=0` setzen.
3. `docker compose up -d --build`
4. Landingpage: `http://localhost:8085/`, Verwaltung: `http://localhost:8085/admin`.

## Onlinebetrieb

Der Container lauscht absichtlich lokal auf Port 8085. Hinter einem HTTPS-Reverse-Proxy auf die Adresse des Hosts weiterleiten; für Docker-Netzwerke ggf. das gemeinsame Netzwerk konfigurieren und direkt auf Port 8000 routen. `COOKIE_SECURE=1` setzen, sobald HTTPS aktiv ist. Kein Standardpasswort verwenden. Upload-Limit am Proxy auf ca. 14 MB setzen, Login-Endpunkt zusätzlich rate-limiten. Keine Zugangsdaten veröffentlichen. Die Seite wurde lokal getestet; Deployment, Domain, echte Inserat-Links, Impressum und Datenschutzlinks sind noch einzurichten. Die Beispiel-Ausstattungsdaten wurden aus dem Entwurf übernommen, nicht verifiziert.

## Assets ersetzen

- `static/cars.webp`: Fahrzeuggruppenbild
- `static/bow.png`: Weihnachts-Schleife
- `static/logo.png`: Meisner-Logo (derzeit aus PDF extrahiert)
- `seed/demo-card.webp`: Beispielkarte
- `static/index.html` / `static/site.css`: Texte, Farben, Layout, Footer und Rechtstexte

Nach Änderungen an diesen Dateien: `docker compose up -d --build`. Die hochgeladenen Karten und ihre Status bleiben im benannten Volume `preisfeiertage_data` erhalten. Die Bilder werden für Web-Auslieferung in WebP konvertiert; die Original-Uploads werden nicht separat aufbewahrt.

## Backup / Wiederherstellung

Im Backend „Backup herunterladen“ wählen. ZIP enthält SQLite-Datenbank und die zugehörigen Bilddateien. Wiederherstellung: Anwendung stoppen, bestehendes Volume zusätzlich sichern, ZIP entpacken und `cars.sqlite3` sowie `uploads/` im Datenverzeichnis des Volumes ersetzen (Eigentümer UID 10001), dann starten. Nicht `docker compose down -v` verwenden, außer die Daten sollen absichtlich gelöscht werden. Der Export ist für normale Verwaltung gedacht; für konsistente Backups bei parallelen Änderungen empfiehlt sich ein Snapshot bei gestoppter Anwendung. Keine automatische Sicherung oder Web-Restore-Funktion eingerichtet.

## Entwicklung ohne Docker

`python -m venv .venv`, Umgebung aktivieren, `pip install -r requirements.txt`. Dann `ADMIN_PASSWORD` und `SESSION_SECRET` in der Umgebung setzen und `DEMO_MODE=1 uvicorn app:app --port 8085` ausführen (Linux/macOS). Daten liegen ohne DATA_DIR in `data/`.
