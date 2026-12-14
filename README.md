# Preisfeiertage – Autohaus Meisner

Erster lauffähiger Entwurf: öffentliche Landingpage + passwortgeschütztes Backend. Die fertigen Karten werden als JPG, PNG oder WebP hochgeladen. Fahrzeugname und optionaler direkter Inserat-Link sind separate Felder. Online-Karten erscheinen im Karussell, zurückgehaltene und verkaufte Karten nicht. Die Karten sind antippbar und lassen sich vergrößern. Die Verwaltung bietet auch einen ZIP-Backup-Export.

## Docker / Portainer – Ersteinrichtung (V2/V3)

1. Repository-Dateien ins GitHub-Hauptverzeichnis hochladen. In Portainer: Stacks → Add stack → Repository, Branch `refs/heads/main`, Compose path `compose.yaml`. Keine Environment Variables erforderlich. Alternativ `docker compose up -d --build` ausführen.
2. **Nur im geschützten lokalen Netz starten:** Port 8085 nicht aus dem Internet freigeben, bevor das Admin-Passwort eingerichtet ist. Der erste Besucher der Ersteinrichtung kann das Passwort festlegen.
3. `http://SERVER-IP:8085/admin` öffnen und ein Admin-Passwort mit mindestens 12 Zeichen setzen. Die Einrichtung ist danach gesperrt. Passwort-Hash (PBKDF2-SHA256, 600.000 Iterationen, zufälliges Salt) und zufälliger Session-Schlüssel werden in SQLite im Volume gespeichert. Kein Standardpasswort und keine manuelle Secret-Konfiguration.
4. Landingpage: `http://SERVER-IP:8085/`. Das bestehende Volume beim Update behalten; eine vorhandene Fahrzeugdatenbank wird erweitert, nicht ersetzt. Ältere externe Passwortvariablen werden in V2 nicht mehr verwendet; bei erstmaligem Update muss die Ersteinrichtung im geschützten Netz abgeschlossen werden.

## Update V3 – Kartenrahmen und Animation

V3 enthält die bisherige V2 inklusive Backend, die seitliche Coverflow-Animation (460 ms) und das visuelle Ausblenden der grauen Exportränder per CSS, auch in der Zoom-Ansicht. Bestehende Uploads bleiben unverändert. Die mitgelieferte Demo-Karte ist bereits randlos und wird nicht zusätzlich beschnitten. Die Schnittwerte (`--card-crop` am Ende von `static/site.css`) sind auf das bisherige Kartenformat abgestimmt; bei anderen Bildrändern ggf. anpassen. Bei aktivierter Systemeinstellung für reduzierte Bewegung wird ohne Animation gewechselt.

Alle Dateien aus diesem Ordner in die Wurzel des bestehenden GitHub-Repositories übernehmen. Den vorhandenen Portainer-Stack aktualisieren und das Image aus dem neuen Stand neu bauen. Stackname, Volume `preisfeiertage_data` und vorhandene Environment Variables unverändert lassen. Vor dem Update optional im Backend ein Backup herunterladen. Kein Volume löschen. Anschließend die Website mit Strg+F5 neu laden.

## Onlinebetrieb

Erst nach der Ersteinrichtung über einen HTTPS-Reverse-Proxy veröffentlichen. Port 8085 nicht direkt aus dem Internet erreichbar machen (Firewall / keine Portweiterleitung). Optional die Port-Bindung in compose.yaml auf `127.0.0.1:8085:8000` einschränken, wenn der Proxy auf dem Host läuft. Bei Proxy im Docker-Netz direkt Port 8000 verwenden. Cookie-Sicherheit erkennt HTTPS, sofern der vertrauenswürdige Proxy die korrekten Forwarded-Header liefert; andernfalls optional `COOKIE_SECURE=1` setzen (danach nur HTTPS). Upload-Limit am Proxy auf ca. 14 MB setzen, Login-Endpunkt zusätzlich rate-limiten. Optional `DEMO_MODE=1` für die Beispielkarte; produktiv beim Standard 0 belassen. Deployment, Domain, echte Inserat-Links, Impressum und Datenschutzlinks sind noch einzurichten. Beispiel-Ausstattungsdaten wurden nicht verifiziert.

## Assets ersetzen

- `static/cars.webp`: Fahrzeuggruppenbild
- `static/bow.png`: Weihnachts-Schleife
- `static/logo.png`: Meisner-Logo (derzeit aus PDF extrahiert)
- `seed/demo-card.webp`: Beispielkarte
- `static/index.html` / `static/site.css`: Texte, Farben, Layout, Footer und Rechtstexte

Nach Änderungen an diesen Dateien: `docker compose up -d --build`. Die hochgeladenen Karten und ihre Status bleiben im benannten Volume `preisfeiertage_data` erhalten. Die Bilder werden für Web-Auslieferung in WebP konvertiert; die Original-Uploads werden nicht separat aufbewahrt.

## Backup / Wiederherstellung

Im Backend „Backup herunterladen“ wählen. ZIP enthält SQLite-Datenbank (einschließlich Passwort-Hash und Session-Schlüssel) und die zugehörigen Bilddateien. Backup daher vertraulich und geschützt aufbewahren. Wiederherstellung: Anwendung stoppen, bestehendes Volume zusätzlich sichern, ZIP entpacken und `cars.sqlite3` sowie `uploads/` im Datenverzeichnis des Volumes ersetzen (Eigentümer UID 10001), dann starten. Nicht `docker compose down -v` verwenden, außer die Daten sollen absichtlich gelöscht werden. Der Export ist für normale Verwaltung gedacht; für konsistente Backups bei parallelen Änderungen empfiehlt sich ein Snapshot bei gestoppter Anwendung. Keine automatische Sicherung oder Web-Restore-Funktion eingerichtet.

## Entwicklung ohne Docker

`python -m venv .venv`, Umgebung aktivieren, `pip install -r requirements.txt`. Dann `DEMO_MODE=1 uvicorn app:app --port 8085` ausführen (Linux/macOS) und `/admin` öffnen. Daten liegen ohne DATA_DIR in `data/`.
