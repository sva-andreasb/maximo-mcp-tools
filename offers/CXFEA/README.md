# CXFEA – Erstattung und Auslagen (itemid 488)

Zielbild: [docs/zielbilder.md](../../docs/zielbilder.md#cxfea--erstattungen-und-auslagen). Original-Material: `original/`.

## Stand 2026-12-04: weitgehend umgesetzt, Absenden mit Anhang nicht abgenommen

| Bereich | Stand |
|---|---|
| Dialog `CXFEASS` (Rechnungsnummer, Leistungsdatum, Begründung, Anhänge) | fertig, in PMSCOFFER importiert, Angebot zeigt darauf |
| Positionsliste (Beschreibung, Anzahl, Preis, Summe, Löschen, Hinzufügen) | fertig, Self-Serve-Anpassung 7 (Revision 13), im Test geprüft |
| Gesamtbetrag automatisch (kein „Berechnen“-Button) | fertig, im Test geprüft (32.30, nach Löschen 25.00) |
| Pflichtprüfung Anhang und Begründung beim Absenden | läuft: Ablehnung ohne Anhang mit der Meldung aus `CXOFFFEA_SUBMIT` im Test geprüft |
| Absenden mit Anhang bis zur angelegten SR | **nicht abgenommen** (siehe „Offen“) |
| Langbeschreibung (HTML, über 255 Zeichen) der SR | **nicht geprüft**, weil noch keine SR durchkam |
| Kopf-Felder Telefon, E-Mail, IBAN, BIC, Typ, USt-ID | bewusst nicht gebaut (Entscheidung des Auftraggebers) |

### Bausteine

| Teil | Umsetzung |
|---|---|
| Dialog | `tools/build-cxfea-dialog.py` erzeugt `dialog-CXFEASS.xml` (prüft Wohlgeformtheit). Import siehe unten. |
| Angebot | `PMSCOFFERING.PRESENTATIONXML = CXFEASS` (Rollback: `CXFEA`). Per REST PATCH gesetzt. |
| Positionen | Script `CXFEAAPI` (REST, Aktionen `load`, `add`, `set` mit `description`/`amount`/`price`, `delete`) auf `CXEXPENSES` der Entwurfs-SR. Es rechnet die Summe selbst und schreibt sie in `PMSCCRSPEC` (`ALNVALUE2` Benutzerformat, `ALNVALUE3` deutsch). |
| Oberfläche der Positionen | Self-Serve-Anpassung 7, siehe `apps/SELFSERVE/README.md`. |
| Absenden | `PMSCOFFERING.OFFSUBMITSCRIPT = CXOFFFEA_SUBMIT` (per `CXOFFSETSCRIPT`, `dryrun=0` gesetzt). Prüft DOCLINKS und Begründung, erzeugt die HTML-Langbeschreibung aus `CXEXPENSES`. Das Script ist unverändert. |
| Nicht nötig | Launch Points auf `CXEXPENSES.AMOUNT`/`PRICE` und Änderung an `CXOFFFEA_CALCULATE`. Die Summe kommt aus `CXFEAAPI`. |

### Dialog neu importieren
1. `python3 tools/build-cxfea-dialog.py`
2. PMSCOFFER exportieren: `node tools/appdesigner/export.js /tmp/ad PMSCOFFER <ziel>.xml 1240`
3. Den Dialog hinter `CXFEA` in die Exportdatei einfügen, per `node tools/appdesigner/import.js` zurückspielen.
4. Per erneutem Export prüfen, dass `CXFEASS` drin ist (die Ausgabe von `import.js` ist unklar).

Sicherungen: `apps/PMSCOFFER/PMSCOFFER-2026-12-04-vor-CXFEASS.xml`, Importdatei `…-mit-CXFEASS.xml`.

## Erkenntnisse

- **Felder ohne Beschriftung und doppelt:** Self Serve bildet `sctextbox dataattribute=X` als `PMSCCRSPEC.<x kleingeschrieben>` ab.
  Die Specs liegen im Objekt `PMSCCRSPECV` als `alnvalue1` (CXFEA_RECHNUMMER), `datevalue1` (CXFEA_LEISTUNGSDATUM),
  `alnvalue2` (CXFEA_GESAMTBRUTTO), `alnvalue3` (CXFEA_GERMANBRUTTO, versteckt). Das Original-Dialogfeld Leistungsdatum
  nutzte fälschlich `ALNVALUE2`, es muss `DATEVALUE1` sein.
- **Rendering:** `richtexteditor` wird nicht angezeigt, stattdessen `multilinetextbox`. `table`, `tabledetails`, `pushbutton`
  und der `CXCALC`-Button gehen nicht (daher die Positionsliste als App-Anpassung).
- **Client überschreibt Serverwerte:** Self Serve schickt die Angebotsfelder bei jeder Änderung und beim Absenden zurück.
  Die Anpassung setzt deshalb `CXFEA_GESAMTBRUTTO` und `CXFEA_GERMANBRUTTO` clientseitig aus der Antwort von `CXFEAAPI`
  und blendet `CXFEA_GESAMTBRUTTO` aus (`hiddenModel`).
- **Jython:** `expSet.reset()` vor dem Summieren verwarf die ungespeicherte neue Zeile. Deshalb kein `reset()` in `computeTotal`.
- **Preis:** Der Server akzeptiert `12.5`. `toNumber` kann auch Komma, der Eingabefeld-Client liefert Punkt.
- **Submit:** Self Serve ruft nur `OFFSUBMITSCRIPT` auf, nicht `ADDTOCARTSCRIPT`. `rc` und `errmsg` kommen über `OUTLOG` zurück
  und erscheinen als `CTGRC2515E – The submit cart validation script … failed with the following error: …`.
- **Build:** `publish.js` gibt am Ende oft einen veralteten `BUILD_FAILURE_ERROR` aus. Maßgeblich sind die neue Revision in
  `MAFAPPDATA` und das Build-Log (`node tools/appconfig/buildlog.js <statedir> [APP]`).

## Test

`tests/selfserve/cxfea-flow.js` (als `claudeai`, legt Entwurfs-SRs an):

```
cd maximo-mcp-tools; set -a; . ./.env.selfserve; set +a
node tests/selfserve/cxfea-flow.js                          # Positionen, Summe, Löschen
node tests/selfserve/cxfea-flow.js --submit                 # zusätzlich: Absenden ohne Anhang muss abgelehnt werden
node tests/selfserve/cxfea-flow.js --submit --attach-first  # Anhang vor dem ersten Absenden hochladen (siehe „Offen“)
```

Ergebnis des letzten vollständigen Laufs (ohne `--attach-first`): Positionsliste, ausgeblendetes „Sum“, Gesamtbetrag 32.30 und 25.00,
Leistungsdatum übernommen und „Submit ohne Anhang abgelehnt“ sind OK. Der Lauf mit `--attach-first` wurde angelegt, aber **nicht
bis zum Ende ausgewertet** (die Sitzung wurde abgebrochen). Er ist der nächste Schritt.

Hilfsprogramme: `tests/selfserve/diag-cxfea.js` (Seitenaufbau), `tests/selfserve/diag-date.js` (Datumsfeld).

## Behoben 2026-12-07: Fokus sprang beim Tippen auf „Position hinzufügen“

`smart-input on-change` feuert bei jedem Tastendruck. Jede Taste löste `CXFEAAPI set` aus, sperrte die Buttons
(`cxFeaBusy`) und lud die Positionsliste neu, dadurch verlor das Feld den Fokus. Jetzt: Speichern erst nach 600 ms Tipp-Pause,
dabei keine Sperre und kein Neuladen, nur Summen und Gesamtbetrag werden aktualisiert. Offene Eingaben werden vor
Hinzufügen, Löschen und Absenden gesendet (`cxFeaFlush`). Test: `tests/selfserve/cxfea-typing.js` (tippt Taste für Taste).

## Behoben 2026-12-07: Absenden nach Ablehnung, Datumsfeld, Begründung

Abgenommen mit `node tests/selfserve/cxfea-flow.js --submit`: SR 1362 in Status APPR, Langbeschreibung mit Tabelle,
Gesamtbetrag, Anhang `beleg.txt` (DOCLINKS) und Begründung.

- **Pflichtprüfung im Browser** (`cxFeaPrecheck` im Submit-Wrapper): Anhang (wartende Uploads in `offeringAttachmentDS`
  oder schon gespeicherte `doclinks` der SR) und Begründung (`SR.pmscreporteddetails`, Text-Area bindet an `item.tablevalue`).
  Lehnt erst der Server ab, verwirft Self Serve den Entwurf und ein zweites Absenden scheitert. Die Prüfung in
  `CXOFFFEA_SUBMIT` bleibt als Absicherung. Hinweis: Anhänge lädt Self Serve erst beim Absenden hoch (`attachFile`).
- **Datumsfeld** (`cxKeepClientDates`): CDUICRUPDATE liefert das Datum im Kurzformat des Benutzers (`12/1/26`, `24.12.26`),
  Self Serve liest es als Jahr/Monat/Tag. Die Antwort bekommt jetzt den Browser-Wert zurück.
- **Begründung fehlte in der Langbeschreibung:** `SR.PMSCREPORTEDDETAILS` ist nicht persistent und im Submit-Script leer.
  `CXOFFFEA_SUBMIT` 1.6 nimmt dann die bisherige Langbeschreibung (dort steht die Begründung).

## Offen

1. **Absenden mit Anhang.** Beobachtung im Test: Nach dem abgelehnten Absenden (ohne Anhang) ist die Entwurfs-SR 1348 weg,
   ein neuer Entwurf 1349 existiert. Der zweite Absende-Versuch auf derselben Seite scheiterte mit
   `An error occurred: there is no Service Request to be submitted` (`STEP: GET-SR`, `CDUICRSUBMIT`). Das Absenden mit Anhang
   wurde deshalb nie erfolgreich geprüft. **Der alte Test meldete hier fälschlich OK**, weil er nur auf die Anhang-Meldung
   prüfte. Das ist korrigiert. Warum die SR nach dem Fehler verschwindet, ist **nicht geklärt** (`CDUICRSUBMIT` ruft
   `cr.submitCR(requestBody)` auf, das ist Java und nicht lesbar). Vermutung, nicht belegt: der Fehler im Submit-Script rollt den
   Entwurf zurück. Dann muss der Anhang vor dem ersten Absenden da sein. Das prüft `--attach-first`.
2. **Kommen Anhänge vor dem Absenden an der SR an?** Im Test wurde `beleg.txt` hochgeladen und in der Liste angezeigt. Ob
   `SR.DOCLINKS` serverseitig gefüllt ist, ist nicht geprüft. Per `CXAIQUERY` (`object=DOCLINKS`, `ownertable=SR`, `ownerid=<SR-ID>`) prüfbar.
3. **Langbeschreibung** der angelegten SR (Tabelle, Gesamtbetrag, Anhänge, Begründung, über 255 Zeichen) und die
   `CXEXPENSES`-Zeilen und Spec-Werte nach erfolgreichem Absenden prüfen (`CXAIQUERY`).
4. **Datumsanzeige.** Der Datumsauswähler zeigt den gewählten Tag falsch an (gewählt 1. Dezember 2026, angezeigt `1/26/12`).
   Der Server bekommt `12/1/26` (`CDUICRSUBMIT` und `CDUICRUPDATE`), das ist richtig. Ursache vermutlich in Format `n/j/y` des
   Datumsfelds (Pattern `\d{1,2}/\d{1,2}/\d{4}` passt dazu nicht). **Nicht geklärt**, ob es nur die Anzeige betrifft.
   Tippen ins Feld funktioniert nicht (falscher Wert oder leer), der Kalender lässt sich nur über `_flatpickr.open()` öffnen,
   weil das Icon vom Input überdeckt wird.
5. **Fehler nach Absenden nicht erneut sendbar:** Nach einer Ablehnung bleibt `Submit` gesperrt, bis ein Feld geändert wird.
6. Die Entwurfs-SRs der Tests (1317, 1325 bis 1328, 1337, 1346, 1347, 1349 u. a.) gehören `claudeai` und sind harmlos.
