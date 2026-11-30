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
- **CXFEA**: automatische Summe über Attribut-Launch-Points funktioniert, weil jede Änderung an den Server geht.
- `helpgrid` (Hinweistexte) wird ignoriert: durch `statictext` ersetzen.
