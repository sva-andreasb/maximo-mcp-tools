# Stand und nächste Schritte (2026-11-30, 08:55 Uhr)

## Stand
- Material der 4 Angebote liegt unter `offers/<ITEMNUM>/original/`, Videos in den Projektdateien `videos/`.
- Testsystem per HTTPS aus der Cloud erreichbar (Host in Umgebung *Default* und *maximo-mcp-tools* freigegeben).
- API-Key als Network Secret (Header `apikey`) von Andreas angelegt. In der ersten Sitzung schlug das
  Einfügen fehl ("injection failed"), vermutlich weil Secrets erst in neuen Sitzungen greifen.
- `CXAISCRIPTADMIN` ist im System angelegt und als MCP-Tool freigegeben (erscheint erst in neuen Sitzungen).
- Früher per MCP angelegte Scripts `CXSSOFFERANALYZE`, `CXSSOFFERFIX`, `CXLICOFFAPI`: Ergebnis noch **nicht verifiziert**.

## Nächste Schritte
1. `curl -s $MAXIMO/api/whoami` muss ohne eigenen Header den Benutzer liefern (Secret wird eingefügt).
2. Alle CX*-Scripts per REST exportieren (`/api/os/mxapiautoscript?oslc.select=*&oslc.where=autoscript="CX%"`)
   nach `scripts/autoscripts/` und committen.
3. Die drei früheren Scripts gegen die Originale und echten Angebotsdaten prüfen, Befunde in `docs/`.
4. Angebote der Reihe nach migrieren: CXJUMP, CXSWANTRAG, CXLICOFF, CXFEA (siehe `docs/architektur.md`).

## Update 2026-11-30, Prüfung der früheren Scripts
- Network Secret greift weiterhin nicht: HTTP 502 `injection failed ("gtmdemo…techzone.ibm.com")`.
- `CXAISCRIPTADMIN` funktioniert als MCP-Tool; alle CX*-Scripts exportiert nach `scripts/autoscripts/`
  (+ `meta/` mit Variablen und Launch Points).
- Befunde in `docs/pruefung-fruehere-scripts.md`: Analyse lauffähig, aber lückenhaft (Scripts mit Status
  Draft werden übersprungen, Angebots-Scripts und PRESENTATIONXML fehlen); Fix PRESENTATION_DEFAULT nicht
  ausführen; CXLICOFFAPI per MCP unbenutzbar (keine IN-Variablen), CXLICOFFBUTTONCHECK ohne Launch Points.
- CXEXPENSES-Feld ist AMOUNT (Andreas): CXOFFFEA_CALCULATE/SUBMIT im System korrigiert, CXAISCRIPTADMIN 0.2 (Umlaute).

## Update 2026-11-30 (abends): CXSWANTRAG läuft in Self Serve
- Ursache des JS-Fehlers `reading 'label'`: mehrere `<section label>` im ersten Reiter (siehe `docs/self-serve-dialog-parser.md`).
- Dialog `CXSWAntrag05SS` in PMSCOFFER importiert (Sicherung `apps/PMSCOFFER/PMSCOFFER-2026-11-30-vor-CXSWAntrag05SS.xml`),
  `CXSWANTRAG` per REST-PATCH umgehängt. Smoke-Test als `claudeai`: Seite lädt, Felder sichtbar, nichts abgeschickt.
- `CXSSOFFERLIB` 1.0.4 mit Regel `SECTION_LABEL_FIRST_TAB`. Test: `python3 tests/test_section_label_rule.py` (6 Tests,
  bilden die Regel nach, da es kein lokales Jython gibt) und Lauf von `script_cxssofferanalyze` gegen das Livesystem.
- Offen: Ziel von `CXLAUNCH_ANFNEU` (Fachbereich), Software-Lookup mit Bild (MAF), Datumsfelder, Pflichtmarker bei
  „Lokale Installation auf folgendem System“, `bob` und `CTGRC2508E` (Administrator).
- Nächste Angebote: CXLICOFF (Dialog `cxlicoff`) und CXFEA (Dialog `CXFEA`), siehe `docs/zielbilder.md`.
- Tests: `tests/selfserve/` laufen gegen das Livesystem und legen bei jedem Lauf Entwurfs-SRs für `claudeai` an.

## Update 2026-12-04: CXFEA weitgehend umgesetzt (Zwischenstand zur Übergabe)
- Fertig: Dialog `CXFEASS`, Script `CXFEAAPI`, Self-Serve-Anpassung 7 (Positionsliste, Revision 13), `OFFSUBMITSCRIPT=CXOFFFEA_SUBMIT`.
- Im Test geprüft: Positionen hinzufügen, ändern, löschen, Gesamtbetrag, Ablehnung ohne Anhang.
- **Nicht abgenommen:** Absenden mit Anhang bis zur SR, Langbeschreibung, Anhänge an der SR, Datumsanzeige.
  Nächster Schritt: `node tests/selfserve/cxfea-flow.js --submit --attach-first`, danach SR per `CXAIQUERY` prüfen.
  Alles Weitere in `offers/CXFEA/README.md` unter „Offen“.
- Angebote: CXJUMP, CXSWANTRAG, CXLICOFF laufen, CXFEA siehe oben.
