# Prüfung der früher erstellten Scripts (2026-11-30)

Geprüft: `CXSSOFFERANALYZE`, `CXSSOFFERFIX` (beide dünne Wrapper um `CXSSOFFERLIB`) und `CXLICOFFAPI`.
Export per MCP-Tool `CXAISCRIPTADMIN` (action=get) nach `scripts/autoscripts/` (Quelltext) und
`scripts/autoscripts/meta/` (Variablen, Launch Points, Status). Zusätzlich die Original-Scripts der
Angebote aus dem System exportiert und mit `offers/*/original/artifacts/` verglichen.

## Zugang

| Prüfung | Ergebnis |
|---|---|
| REST mit Network Secret (`curl $MAXIMO/api/whoami`) | **schlägt fehl**: HTTP 502 vom Proxy, Text `injection failed ("gtmdemo.manage.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com")` |
| MCP-Tool `script_cxaiscriptadmin` | **funktioniert** (list/get getestet, 13 CX*-Scripts sichtbar) |

Auffällig: `CXAISCRIPTADMIN` meldet für alle Scripts `aitool=false`, obwohl mindestens 4 davon als MCP-Tool
erscheinen. Vermutlich liest das Script das falsche Attribut. Kleinigkeit, beim nächsten Update korrigieren.

## Laufzeitbefund der Analyse (alle 4 Angebote, `script_cxssofferanalyze`)

Alle vier: Status ACTIVE, PRESENTATIONTYPE = CUSTOM, `worksInSelfServe=false`. Gemeldet werden jeweils
`DIALOG_BEANCLASS` (PmScInputSpecBean), `CONTROL_BEANCLASS` (PmScExtendedTooltipBean, bei CXFEA auch
IEMSWDPmScComplexItemBean), Custom-Events und "unbekannte" Steuerelemente.

| Angebot | Dialog (PRESENTATIONXML) | Custom-Events | Scripts am Angebot (PMSCOFFERINGEXT) |
|---|---|---|---|
| CXJUMP | CXOnlyLinkButton | CXJUMPTOAPP | – |
| CXSWANTRAG | CXSWAntrag05 | CXLAUNCH_ANFNEU | (nicht ausgelesen) |
| CXLICOFF | cxlicoff | CXLICOFFYYES/YNO/NYES/NNO, CXLICOFFSAVE, toggleselectrow | PREPOPULATION=CXLICOFFNEWSR, ADDTOCART=CXLICOFFSRCHANGES |
| CXFEA | CXFEA | CXCALC, deleteRow | (vermutlich OFFSUBMIT=CXOFFFEA_SUBMIT, nicht ausgelesen) |

## Befunde CXSSOFFERLIB (Analyse/Fix)

Grundsätzlich lauffähig, liefert aber ein **unvollständiges und teils irreführendes Bild**:

1. **Scripts werden nie geprüft.** `_scripts()` lädt nur AUTOSCRIPT mit `status='ACTIVE'`. Alle CX-Scripts
   im System haben Status *Draft* (laufen trotzdem, entscheidend ist `active=1`). Ergebnis: kein einziger
   `SCRIPT_CLASSIC_UI`-Befund, obwohl `CXJUMPTOAPP` `psdi.webclient`/`WebClientEvent` nutzt.
   Fix: Filter auf `active=1`.
2. **Angebots-Scripts werden nicht ausgewertet.** Die Felder `PREPOPULATIONSCRIPT`, `ADDTOCARTSCRIPT`,
   `OFFSUBMITSCRIPT` (PMSCOFFERING/PMSCOFFERINGEXT) fehlen in der Logik. Gerade diese tragen die Fachlogik.
3. **Events werden nicht mit Scripts verknüpft.** Custom-Events (CXCALC, CXLICOFF*, CXJUMPTOAPP …) sind
   Action-Launch-Points; die Analyse meldet nur "ohne Wirkung", nennt aber das zuständige Script nicht.
4. **Dialog-ID nur zufällig gefunden.** Das richtige Attribut ist `PRESENTATIONXML`, es fehlt in
   `CFG.dialogIdAttr`. Bei CXLICOFF und CXFEA wurde die ID über `ITEMNUM` "erkannt", weil Dialogname und
   Angebotsnummer gleich sind. Fix: `PRESENTATIONXML` als ersten Kandidaten eintragen.
5. **Katalogprüfung läuft nie** ("Zuordnungstabelle nicht gefunden"). Die Zuordnung steckt hier offenbar
   in `CATALOGCLASSSTRUCTURE` (JSON mit CATOFFMAP/Klassifikation). Logik muss darauf umgestellt werden.
6. **HIDDEN_MANDATORY ist toter Code**: ITEMSPEC hat kein Hidden-Attribut; alle Spec-Attribute sind ohnehin
   nicht Pflicht.
7. **Schweregrade sind Heuristik, nicht belegt.** `PmScInputSpecBean` steht auf jedem Angebotsdialog (auch
   auf IBM-Standarddialogen) und wird trotzdem als ERROR gewertet. Die Liste `SS_KNOWN_TAGS` ist laut
   Kommentar selbst nur eine Annahme. Ob Self Serve 9.2 Custom-Präsentationen überhaupt rendert, ist noch
   **nicht** am System geprüft (Playwright-Test steht aus).
8. **Der einzige angebotene Fix `PRESENTATION_DEFAULT` ist keine Migration.** Er stellt die Präsentation
   auf Standard um und verwirft damit den Dialog samt Tabellen/Buttons. Für CXLICOFF und CXJUMP bliebe
   ohne ITEMSPEC-Attribute nur die Beschreibung übrig. **Nicht scharf ausführen.** Höchstens als
   bewusster Fallback nach Entscheidung.
9. Kopfkommentar von CXSSOFFERLIB beschreibt einen alten Aufrufweg (`invokeScript(name, func, args)`);
   tatsächlich läuft der Aufruf über Kontextvariablen (`cxFunction`, `cxParams`, …). Nur Doku.

## Befunde CXLICOFFAPI

Fachlicher Abgleich mit den Originalen (CXLICOFFNEWSR, CXLICSRUPDATESEL, CXLICSRSAVE, CXLICOFFSRCHANGES):
die Logik ist **weitgehend gleichwertig** (Vorbelegung YES/NO, Zeilen verschieben, Langbeschreibung
"From Yes/No Table … Set to Yes/No/Nothing", CXLICDATA aktualisieren). Abweichungen und Fehler:

1. **Als MCP-Tool unbenutzbar**: Das Script hat keine IN-Variablen, das Eingabeschema ist leer. Jeder
   MCP-Aufruf endet mit `{"action":"load","error":"Parameter 'ticketid' fehlt"}` (heute so getestet).
   Nur per REST `/maximo/api/script/CXLICOFFAPI` mit Parametern nutzbar, und REST geht aus der Cloud
   derzeit nicht (siehe Zugang).
2. **Annahme zu CXLICOFFBUTTONCHECK ist falsch**: Das Script verlässt sich darauf, dass die
   Attribut-Launch-Points (CLYYES, CLYNO, CLNYES, CLNNO) das Gegenfeld zurücksetzen. Laut Export hat
   `CXLICOFFBUTTONCHECK` im System **keine Launch Points**. Dann können YES und NO gleichzeitig gesetzt
   sein. Entweder Launch Points anlegen oder die Exklusivität in der API selbst setzen.
3. **Eigene Entwurfs-SR statt Self-Serve-SR**: Die API legt eine eigene SR ("LicOff Demo", Status NEW)
   an bzw. nimmt die jüngste offene. Self Serve erzeugt beim Bestellen eine eigene SR; beide Wege sind
   nicht verbunden. Außerdem wird nur befüllt, wenn die Tabellen leer sind, also kein Refresh, wenn sich
   CXLICDATA zwischendurch ändert (Original befüllt bei jeder neuen SR).
4. **Status APPR wird direkt gesetzt**, im Original passiert das außerhalb des ADDTOCART-Scripts. Kann
   gewollt sein, ist aber eine Verhaltensänderung.
5. **Kein Frontend**: Es gibt noch nichts in Self Serve, das die API aufruft. Sie ist ein Baustein für
   eine spätere MAF-Erweiterung, kein lauffähiger Ersatz.

## Abgleich Original-Scripts im System vs. Repo-Material

Identisch bis auf Log-Zeilen, außer:

- `CXOFFFEA_CALCULATE` und `CXOFFFEA_SUBMIT` nutzen im System das Feld `COUNT`; das Migration-Manager-Paket
  (`DDMETADATA_1`) definiert in CXEXPENSES aber `AMOUNT`. Das Word-Dokument nutzt `COUNT`.
  Andreas hat bestätigt: das Feld heißt `AMOUNT`. **Behoben am 2026-11-30**: beide Scripts im System auf
  `AMOUNT` umgestellt (per CXAISCRIPTADMIN gespeichert und per Re-Export geprüft; Zeilenenden jetzt LF).
- Dafür musste zuerst `CXAISCRIPTADMIN` korrigiert werden (Version 0.2): `str()` auf Parametern brach bei
  Umlauten im Quelltext mit `'ascii' codec can't encode character` ab, jetzt `unicode()`.
  Die IN-Variable `active` fehlte im System; Andreas hat sie am 2026-11-30 angelegt (im MCP-Schema erst nach Neuerkennung bzw. in neuer Sitzung sichtbar).

## Empfehlung

- CXSSOFFERLIB in Punkten 1–5 korrigieren (klein, risikoarm) und `PRESENTATION_DEFAULT` aus `ALL`
  herausnehmen, damit es nicht versehentlich läuft.
- CXLICOFFAPI: IN-Variablen (`action`, `ticketid`, `table`, `id`, `ids`, `field`, `value`) anlegen,
  Exklusivität YES/NO selbst sicherstellen, Anbindung an die Self-Serve-SR klären.
- Für die eigentliche Frage "läuft das Angebot in Self Serve?" einen Playwright-Test gegen die echte
  Self-Serve-Oberfläche bauen; die statische Analyse allein reicht nicht.

## Update 2026-11-30: CXSSOFFERLIB 1.0.2 (Punkt 7 und 8 behoben)

- `DIALOG_BEANCLASS` / `CONTROL_BEANCLASS` jetzt nur noch INFO (Beans stehen auf jedem Angebotsdialog und stören Self Serve nicht).
- `addtofav`, `deletefav`, `rateoffering`, `pmscsh_viewattachments` in `SS_OK_EVENTS` (eingebaute Aktionen, im Self-Serve-Screenshot sichtbar).
- `PRESENTATION_DEFAULT` aus `FIXABLE` entfernt: der Fixer bietet es nicht mehr an, `fixes=PRESENTATION_DEFAULT` meldet `unknownFixes`.
- Im System gespeichert (per `CXAISCRIPTADMIN`, erst Dry-Run, dann scharf). Ergebnis: CXJUMP `worksInSelfServe=true`, `broken=0`.
- Version 1.0.3: `SS_KNOWN_TAGS` an `self-serve-dialog-parser.md` angeglichen (u. a. `tab`, `hyperlink`, `richtextviewer`,
  `srmpushbutton`, `recordimage`, `blankline`). `pushbutton` und `helpgrid` bleiben unbekannt, weil Self Serve sie ignoriert.
  CXJUMP: keine WARNING mehr, nur noch INFO. CXSWANTRAG: `worksInSelfServe=true`, WARNINGs für `CXLAUNCH_ANFNEU`,
  `shippingInfo` (Event-Zuordnung offen) sowie `helpgrid` und `tabledetails`.
- Offen: Punkte 1-5 (Status-Filter, Angebots-Scripts, Event-Zuordnung, Dialog-ID, Katalogprüfung).
