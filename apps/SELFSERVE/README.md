# Self-Serve-App (MAF) anpassen

Stand 2026-12-01. Die Self-Serve-App wird über **Application configuration** angepasst
(`https://appconfig.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com/`, im Manage-Menü unter Application administration).
Der Host muss in der Cloud-Umgebung freigegeben sein (in *Default* erledigt). `claudeai` ist in MAFCONFIGADMIN.
Die alte Meldung „403 auf graphite/MAFCONFIG“ war nur der fehlende Host, keine fehlenden Rechte.

## Dateien
- `original/`: Quelltext von SELFSERVE 9.2.44.0 vor der Anpassung (app.xml, AppCustomizations.js, cart-details.xml, lookups.json).
- `custom/app.xml`: erzeugt mit `python3 tools/build-selfserve-custom.py` aus `original/app.xml`.
- `custom/AppCustomizations.js`: Logik der Anpassungen (von Hand gepflegt).

## Veröffentlichen
`node tools/appconfig/publish.js <statedir> SELFSERVE apps/SELFSERVE/custom` speichert geänderte Dateien
(PUT `config/server/application/SELFSERVE`) und startet Publish (POST, Dauer etwa 1 bis 2 Minuten).
Kontrolle: neue Zeile in MAFAPPDATA (`appid='SELFSERVE'`, REVISION steigt). Build-Log: `config/server/logs/SELFSERVE/download` (ZIP).
Lieferungen 2026-12-01: Revision 1 (07:58 UTC), Revision 2 (08:10 UTC, ohne Auswahl-Checkboxen), Revision 3 (10:10 UTC, Optik und Lizenzliste).

**Zurücksetzen:** `node tools/appconfig/publish.js <statedir> SELFSERVE apps/SELFSERVE/original`.

Stolperstein: Bindings mit `[...]` wie `{app.state.map[item.value]}` brechen den Build
(„Expected `:` but found `null`“ in `RepeatAv_7rItem.jsx`). Werte lieber in JS vorberechnen.

## Anpassung 1: Software-Lookup mit Bildern (CXSWANTRAG)
- Felder mit Table-Domain `CXSWLOOKUP` bzw. Lookup `CXSWCATLOOKUP4` öffnen über die Lupe den Dialog
  `cx_sw_img_lookup`: Liste mit Bild (32x32), Software und Beschreibung, mit Suche. Klick übernimmt SWNAME ins Feld,
  danach läuft wie beim Standard-Lookup `CDUICRUPDATE`.
- Unter dem Feld erscheint das Bild der gewählten Software.
- Daten: Automation Script `CXSWLOOKUPIMG` (TLOAMSOFTWARE mit Bild aus IMGLIB als data-URL, gleicher Filter wie CXSWLOOKUP).
- Umsetzung: `AppCustomizations.pageInitialized/pageResumed` ersetzt auf der Seite `offering` die Methode
  `bindLookupData` des OfferingControllers nur für diese Felder. Alle anderen Lookups bleiben unverändert.
- Test: `node tests/selfserve/cxswantrag-lookup.js "Word Office XP Standard"`, Screenshots unter
  `snapshots/selfserve/2026-12-01/cxswantrag-lookup/`.
- Achtung bei Updates: ein IBM-Update von SELFSERVE bringt eine neue `app.xml`. Dann `original/` neu holen,
  `tools/build-selfserve-custom.py` erneut laufen lassen und veröffentlichen.

## Anpassung 2: Optik der Angebotstexte (alle Angebote)
Statictexts aus den Dialogen (Überschriften, Hinweise, Links) rendert Self Serve als Rich-Text-Anzeige mit weißem Hintergrund
und 150px Mindesthöhe. `AppCustomizations.cxInjectCss` setzt für diese Anzeigen (`emrvd[n]`) Hintergrund transparent und
Mindesthöhe 0. Andere Rich-Text-Anzeigen der App sind nicht betroffen.

## Anpassung 3: Reiter „Bereits zugeordnete Lizenzen“ (CXSWANTRAG)
Die Dialog-Tabelle `PMSCAFFECTEDPERSON.TLOAMLICINTDIST` kann Self Serve nicht lesen (Self-Serve-Tabellen zeigen nur Zeilen,
die im Antrag erfasst werden) und zeigte sie als leere Tabelle „Add Building“. Sie ist aus dem Dialog entfernt.
Stattdessen zeigt die App in diesem Reiter eine Liste aus Script `CXSWLICENSES` für die Person aus „Beantragt für“
(`showSelectedTab` des OfferingControllers wird ergänzt). Im Testsystem hat nur `LIBERI` eine Zuordnung (Lizenz 1001, Notepad++).
Diagnose/Screenshots: `node tests/selfserve/diag-cxswantrag-layout.js`, `snapshots/selfserve/2026-12-01/cxswantrag-layout/`.

## Anpassung 4: Bedingte Felder (CX_RULES, 2026-12-02)
`CX_RULES` in `AppCustomizations.js`: Zielfeld nur sichtbar und Pflicht, wenn ein anderes Feld einen bestimmten Wert hat.
Erste Regel (CXSWANTRAG): „Lokale Installation auf folgendem System“ (`CX_SWANTRAG_ASSET`) nur bei „Lokale Installation“
(`CX_SWANTRAG_LOCAL`) = `Yes`. Die Regel läuft nach dem Laden des Entwurfs und nach jeder Antwort von `CDUICRUPDATE`.
Self Serve prüft beim Absenden `requiredModel && !hiddenModel`, die Pflicht greift also nur bei „Yes“.

Warum nicht nur auf dem Server: `CDUICRUPDATE` übernimmt die Kennzeichen, die der Client mitschickt (`spi:ishidden`,
`spi:isrequired`). Flags aus einem Launch Point werden damit überschrieben (getestet mit `tests/selfserve/diag-cxswantrag-update.js`).
Serverseitig läuft zusätzlich `CXSWLOCALINST` (Attribut-Startpunkt `TICKETSPEC.ALNVALUE`): bei „No“ wird ein erfasster
Systemname geleert. Ein Init-Startpunkt auf TICKETSPEC (`CXSWLOCALINST_INIT`) hat das Anlegen des Entwurfs scheitern
lassen und ist inaktiv. Startpunkte legt `CXAIADDLP` an.
Test: `node tests/selfserve/diag-cxswantrag-update.js Yes No` (Ausgabe: Feld vorher unsichtbar, nach Yes sichtbar mit Pflicht-Stern,
nach No unsichtbar). Revision 5 (2026-12-02 14:31 UTC).

## Anpassung 5: Zwei Spalten auf der Angebotsseite (alle Angebote, 2026-12-02)

- Ab 1056 px Breite stehen die Felder eines Angebots in zwei Spalten (max. 1200 px Gesamtbreite). Auf schmalen Bildschirmen und am Handy bleibt alles einspaltig.
- Felder werden oben bündig ausgerichtet (`align-items: flex-start`). Mit `flex-end` stand ein Feld neben einem Dropdown tiefer, weil das Dropdown-Feld rund 20 px höher ist (größere Box und Abstand darunter). Texte (Rich-Text), mehrzeilige Felder (textarea) und Tabellen nehmen weiter die volle Breite ein.
- Quelle: `custom/two-columns.css`. Der Inhalt wird ohne Kommentare als `CX_TWO_COLUMNS_CSS` in `AppCustomizations.js` gespiegelt und zusammen mit Anpassung 2 als `<style id="cx-selfserve-css">` eingefügt. Nach Änderungen an der CSS-Datei beide Stellen anpassen.
- `cxStartEmptyMarker` (MutationObserver, 150 ms entprellt) markiert Feld-Container (`q9p4w[n]`) ohne sichtbaren Inhalt mit `cx-empty`, damit ausgeblendete Felder keine Lücken in der Spalte lassen.
- Stolperfalle: `cx-empty` darf **nicht** `display:none` setzen. Sonst gilt der Container dauerhaft als leer und ein bedingt eingeblendetes Feld (Anpassung 4) erscheint nie wieder. Deshalb wird er nur auf Breite/Höhe 0 zusammengeschoben, und die Sichtbarkeitsprüfung schaut nur auf Vorfahren bis zum Container.
- Test: `tests/selfserve/diag-cxswantrag-update.js Yes No` (Systemfeld vorher unsichtbar, bei Yes sichtbar, bei No wieder unsichtbar).

## Anpassung 6: CXLICOFF-Tabellen mit Mehrfachauswahl (2026-12-03)

- In den Reitern „Marked as Yes or unworked“ und „Marked as No“ (erkannt am Reiter-Label) erscheint `cxlobox`:
  Hinweistext, Buttons „Mark as Yes“, „Mark as No“, „Save and refresh“ und je Reiter eine Tabelle
  (`cx_lo_yes_ds` / `cx_lo_no_ds`, `selection-mode="multiple"`, Suche, 20 Zeilen je Seite, Ja/Nein-Button je Zeile).
- Daten und Aktionen über Script `CXLICOFFAPI` (POST mit JSON-Body `action`, `ticketid`, …). Die Ticket-ID kommt aus
  `page.state.ticketID` (setzt Self Serve nach CDUIDRAFTCR).
- Controller-Methoden `cxLoSetRow`, `cxLoMark`, `cxLoSave` werden in `cxPatch` am OfferingController ergänzt.
- Stolperfalle beim Bauen: `button-group` kennt kein `padding-top` (Build bricht ab). Unbekannte Attribute meldet das
  Build-Log als `[ERROR]: The property … is not defined in the registry`.

## Anpassung 7: CXFEA-Positionsliste (2026-12-04, Revision 13)

- Wenn `page.state.itemnum == 'CXFEA'` und eine `page.state.ticketID` da ist, erscheint `cxfeabox` (Datasource `cx_fea_ds`):
  je Position Beschreibung, Anzahl, Brutto-Preis, Summe (nur Anzeige) und „Löschen“, darunter „Position hinzufügen“ und
  „Gesamtbetrag EUR (brutto): …“. Der Start prüft per Intervall (`cxFeaStart`).
- Daten und Aktionen über Script `CXFEAAPI` (POST mit JSON-Body `action` = `load`, `add`, `set`, `delete`, `ticketid`, …).
  Controller-Funktionen in `AppCustomizations.js`: `cxFeaStart`, `cxFeaRun`, `cxFeaShow`, `cxFeaChange`, `cxFeaAdd`, `cxFeaDelete`.
- Der Client schickt die Angebotsfelder bei Änderung und Absenden zurück und überschreibt Serverwerte. Deshalb setzt die
  Anpassung `CXFEA_GESAMTBRUTTO` und `CXFEA_GERMANBRUTTO` aus der Antwort von `CXFEAAPI` selbst und blendet das Feld
  `CXFEA_GESAMTBRUTTO` aus (`hiddenModel`).
- Quelle: `tools/build-selfserve-custom.py` (Abschnitt 6) erzeugt `custom/app.xml`, die Logik steht in `custom/AppCustomizations.js`.
- Veröffentlichen: `tools/appconfig/publish.js` (braucht `<statedir>/ac-state.json`, legt sie bei vorhandenem Verzeichnis selbst an).
  Dessen Schlussmeldung `BUILD_FAILURE_ERROR` kann veraltet sein. Maßgeblich: neue Revision in `MAFAPPDATA` und
  `node tools/appconfig/buildlog.js <statedir> [APP]` (lädt das Build-Log-ZIP).
- Test: `node tests/selfserve/cxfea-flow.js`, Details in `offers/CXFEA/README.md`.

## Anpassung 8: Oberfläche je Angebot (CX_OFFER_UI, 2026-12-07)

- `CX_OFFER_UI` in `AppCustomizations.js` steuert je Angebot: `hideDetailsTab` (Reiter „Offering Details“ entfernen und den
  ersten eigenen Reiter öffnen), `noTable` (Ersatztabelle „Add Building“ `bv2k3` aus), `noAttach` (Anhänge `n_amd` aus).
  Aktiv für CXLICOFF.
- Die Reiterleiste meldet beim Klick die **Position**, Self Serve rechnet daraus den Reiter (`index = Position - 1`). Nach dem
  Entfernen des vorderen Reiters versetzt `showSelectedTab` deshalb um `page.cxTabShift`.
- Die Reiter erst anfassen, wenn sie mit Labels geladen sind; anfangs enthält `dynamicTabDS` einen leeren Platzhalter.
- Die beiden `hidden`-Bedingungen in `app.xml` setzt `tools/build-selfserve-custom.py` (Schritt 8).
- **Stolperfalle (2026-12-07):** Self Serve verwendet die Seite `offering` für alle Angebote weiter, `page.state` bleibt
  erhalten. Zustände der Anpassungen (`cxLoTab`, `cxShowLic`, …) werden deshalb in `cxOfferUiStart` beim Öffnen jedes
  Angebots zurückgesetzt, und `cxLoRun` läuft nur bei CXLICOFF. Test: `tests/selfserve/offer-switch.js`.
