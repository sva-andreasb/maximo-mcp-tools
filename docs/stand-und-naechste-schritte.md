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
