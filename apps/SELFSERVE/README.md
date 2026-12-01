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
Erste Lieferung 2026-12-01: Revision 1 (07:58 UTC), Revision 2 (08:10 UTC, ohne Auswahl-Checkboxen).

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
