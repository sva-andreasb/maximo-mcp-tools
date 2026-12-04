# Wie Self Serve Custom-Dialoge verarbeitet (Analyse 2026-11-30)

Quelle: Self-Serve-Bundle `maximo/oslc/graphite/selfserve/assets/index-*.js` (Maximo 9.2 im Testsystem),
Netzwerkmitschnitt beim Öffnen eines Angebots, Automation Scripts `CDUI*` im System.
Zugriff: Playwright-Session von `claudeai`; dieselbe Session funktioniert auch für REST (`/maximo/oslc/...`).

## Datenfluss
- Angebot laden: `GET oslc/os/CDUIOFF?oslc.where=spi:itemid=<id>&oslc.select=*` liefert u. a. `presentationtype`
  und **`presentationxml`** (der komplette Custom-Dialog als XML). Sicherung der 4 Angebote unter `snapshots/offers/`.
- Entwurf anlegen: `POST oslc/script/CDUIDRAFTCR` (legt Draft-SR/Catalog-Request an, Prepopulation läuft hier).
- **Jede Feldänderung:** `POST oslc/script/CDUICRUPDATE` mit dem geänderten Feld. Die Logik steckt in Java
  (`CDUICR.updateCR`); serverseitige Attribut-Launch-Points und Validierungen laufen dabei, die Antwort
  enthält den aktualisierten `pmscitemdialog`. Damit funktionieren Ja/Nein-Exklusivität und automatische Summen.
- Absenden: `script/CDUIADDTOCART` bzw. `CDUICRSUBMIT`; Sigoptions: `script/CDUISIGOPT`.
- Lookups: jedes `lookup="…"` außer `datelookup` wird zum Domain-Feld; Werte kommen dynamisch vom Server
  (`callDynamicLookupAPI`). **Bilder im Lookup sind nicht vorgesehen.**

## Unterstützte Dialog-Elemente (`translateWidgetIntoField`)
| XML-Element | Self Serve macht daraus |
|---|---|
| `textbox`, `sctextbox`, `multiparttextbox`, `tablecol` | Textfeld; mit `lookup` ein Domain-Feld, mit `datelookup` Datum |
| `checkbox`, `sccheckbox` | Checkbox |
| `statictext` | **HTML** (`plainhtml`), `{0}`-Parameter aus `paramvalues` werden ersetzt |
| `multilinetextbox`, `scmultilinetextbox` | Textarea |
| `combobox`, `sccombobox` | Domain-Feld |
| `richtexteditor` / `richtextviewer` | Rich-Text-Editor bzw. -Anzeige |
| `srmpushbutton` | Button `PMSCOFFERING.<mxevent>`, **nur eingebaute Aktionen** (addtofav, deletefav, rateoffering …) |
| `recordimage` | Bild des Angebots |
| `image`, `hyperlink` | Bild bzw. Link (`pmscsh_viewattachments` = Angebotsdokumente) |
| `table` | eigene Tabelle (`customtable`) mit Relationship; Aktionen nur `addrow` und Zeile bearbeiten |
| `attachments`, `blankline`, `section` | Anhangsbereich, Leerzeile, Abschnitt |
| alles andere (`pushbutton`, `helpgrid`, …) | wird ignoriert („Unknown element type“) |

Reiter (`tab`) werden über einen eigenen Parser übernommen. Tabellenüberschriften sind fest „Add Building“ bzw.
„Table Section“ (Übersetzungsschlüssel `add_building`, `table_section` der App), nicht aus dem Dialog.
Sonderbehandlung gibt es nur für IBM-Dialoge `IEMSWD_MULTI_ASSET` und `IEMSWD_MULTI_SW`.

## Folgen für die Zielbilder
- **Eigene Buttons (`mxevent` CXJUMPTOAPP, CXCALC, CXLICOFF*) sind ohne MAF-Anpassung nicht möglich.**
  CXLICOFF (Massenaktion mit Zeilenauswahl, Save and Refresh) braucht deshalb eine Anpassung der Self-Serve-App.
- **CXJUMP** geht ohne MAF: `statictext` mit HTML-Link, Ziel-App als Parameter.
- **CXSWANTRAG**: Bilder im Lookup brauchen eine MAF-Anpassung; der Rest (Specs, Domain-Lookup) geht mit dem Dialog.
- **CXFEA**: umgesetzt über Dialog `CXFEASS` und eine App-Anpassung für die Positionen (Details `offers/CXFEA/README.md`). Die geplante Summe über Launch Points war nicht nötig.
- `helpgrid` (Hinweistexte) wird ignoriert: durch `statictext` ersetzen.

## `<section label>` im ersten Reiter (belegt 2026-11-30, CXSWANTRAG)
Self Serve bricht mit `Cannot read properties of undefined (reading 'label')` ab, wenn der **erste Reiter** mehrere
`<section label="...">` enthält. Im Bundle sammelt `translateWidgetIntoField` Sections ohne Reiterzuordnung
(`tabindex === -1`) in `customTableSeciton`. `getSpecification` liest dann
`offeringAttributesMetadata.fields[<dieses Array>].label`. Dafür gibt es keinen Eintrag, das Ergebnis ist `undefined`.

| Test (Browser, Antwort von `CDUIOFF` verändert) | Ergebnis |
|---|---|
| Original, 3 Labels im ersten Reiter | Fehler |
| alle Labels entfernt | kein Fehler |
| nur das erste Label behalten | kein Fehler |
| Dialog `CXSWAntrag05SS` | kein Fehler, im System bestätigt |

Nicht getestet: genau zwei Labels. Die Analyzer-Regel `SECTION_LABEL_FIRST_TAB` (CXSSOFFERLIB 1.0.4) meldet ab zwei.
Abhilfe: Label entfernen und ein fettes `statictext` davorsetzen (Dialog-Kopie, siehe `tools/build-cxswantrag-dialog.py`).

Zweiter Befund: Ein `statictext` mit `paramvalue` aus `MAXPROPVALUE` (Datenquelle ohne Beziehung) schickt Self Serve als
`null.propvalue` an `CDUIDRAFTCR`. Antwort `BMXAA4187E … relationship NULL does not exist for business object SR`.
Solche Sections entfernen.

Im aktuellen PMSCOFFER-Export melden `BuildingAccess`, `IEMSWD_MULTI_ASSET` und `IEMSWD_MULTI_SW` zwei Labels im ersten
Reiter (IBM-Dialoge, hier nicht verwendet; die Regel ist für sie nicht geprüft).

## Spec-Felder, Rich Text und Summen (belegt 2026-12-04, CXFEA)
- `sctextbox dataattribute=X` wird als `PMSCCRSPEC.<x kleingeschrieben>` abgebildet. Der Server liefert die Specs je nach Typ
  als `alnvalue1..`, `datevalue1`. Ein Datumsfeld mit `ALNVALUE2` als Slot zeigt falsche Werte, es muss `DATEVALUE1` sein.
- `richtexteditor` wird nicht gerendert, `multilinetextbox` geht. `table`, `tabledetails`, `pushbutton` gehen nicht.
- Der Client überschreibt Serverwerte der Angebotsfelder beim Ändern und Absenden. Berechnete Felder muss die App-Anpassung selbst setzen.
- Datumsfeld: Carbon-DatePicker mit Format `n/j/y`. Tippen wird nicht richtig übernommen, der gewählte Tag wird falsch angezeigt
  (1. Dezember 2026 als `1/26/12`), an den Server geht `12/1/26`.
- Fehler aus dem `OFFSUBMITSCRIPT` (`OUTLOG` = `rc` + Meldung) erscheinen als `CTGRC2515E – … failed with the following error: …`.
  Danach kann die Entwurfs-SR weg sein (ein zweites Absenden meldet `there is no Service Request to be submitted`), Ursache offen.
