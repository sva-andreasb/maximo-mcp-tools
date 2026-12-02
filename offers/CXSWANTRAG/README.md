# CXSWANTRAG

Zielbild: siehe [docs/zielbilder.md](../../docs/zielbilder.md#cxswantrag--software-antrag).

## Befund 2026-11-30: Ursache des JS-Fehlers `reading 'label'`
Self Serve bricht beim Rendern ab (`Cannot read properties of undefined (reading 'label')`, Reiter nicht klickbar),
wenn im **ersten Reiter** des Dialogs `<section label="...">` vorkommen.

- Im Bundle (`index-*.js`, Klasse `LGr`) legt `translateWidgetIntoField` für jede Section ohne Reiterzuordnung
  (`tabindex === -1`) den Namen `PMSCC.<id>` in `customTableSeciton`. `getSpecification` liest danach
  `offeringAttributesMetadata.fields[<name>].label`. Für diese Sections gibt es dort keinen Eintrag, also `undefined`.
- Das Original `CXSWAntrag05` hat im ersten Reiter drei beschriftete Sections: „Softwareauswahl“, „Details / Begründung“
  und eine Section mit Label `&nbsp;`.
- **Belegt per Browser-Experiment ohne Systemänderung** (`tests/selfserve/diag-label-hypothese.js`, die Antwort von
  `CDUIOFF` wird im Browser verändert):

  | Modus | Ergebnis |
  |---|---|
  | `orig` | Fehler `reading 'label'` |
  | `nolabel` (alle Section-Labels im ersten Reiter weg) | kein Fehler, Spezifikationen sichtbar |
  | `onelabel` (nur das erste Label behalten) | kein Fehler |
  | `file` (neuer Dialog `CXSWAntrag05SS`) | kein Fehler, Entwurf wird angelegt |

- Die Annahme „`helpgrid` oder `CXLAUNCH_ANFNEU` blockiert die Seite“ stimmte nicht. Beide werden ignoriert und
  verursachen den Fehler nicht.

## Zweiter Befund: Webclient-Deeplink im Kopfbereich
Die Section „Link zum Angebot“ (statictext mit Parametern aus `MAXPROPVALUE`, Datenquelle ohne Beziehung) schickt Self Serve
als `spi:statictexts` mit `null.propvalue` an `CDUIDRAFTCR`. Antwort: `BMXAA4187E - The relationship NULL does not exist
for business object SR`, Schritt `ADD-SR-TO-CART`. Der erste Reiter bleibt dann leer. Im neuen Dialog entfernt.

## Neuer Dialog `CXSWAntrag05SS`
Erzeugt aus dem Original mit `python3 tools/build-cxswantrag-dialog.py` (Original bleibt unverändert):
1. Section-Labels im ersten Reiter werden zu `statictext` mit Fettschrift.
2. `helpgrid` wird zu `statictext`.
3. Hyperlink `CXLAUNCH_ANFNEU` wird zu `statictext` mit HTML-Link (CXJUMP-Muster, seit 2026-12-01). Ziel vorerst die
   Self-Serve-Suche nach „Anforderung“ (der Antrag existiert in diesem System nicht, laut Andreas in Ordnung).
4. HTML im Label der Software-Auswahl entfernt.
5. Section „Link zum Angebot“ samt Datenquelle `MAXPROPVALUE` entfernt.
6. IDs mit Präfix `ss`, damit nichts mit dem Original kollidiert.

Dateien:
- `offers/CXSWANTRAG/dialog-CXSWAntrag05SS.xml`
- `apps/PMSCOFFER/PMSCOFFER-2026-11-30-mit-CXJumpSS-und-CXSWAntrag05SS.xml` (Importdatei)
- `apps/PMSCOFFER/PMSCOFFER-2026-11-30-vor-CXSWAntrag05SS.xml` (Sicherung vor dem Import, Rücksetzen)
- `apps/PMSCOFFER/PMSCOFFER-2026-11-30-nach-import-check.xml` (Re-Export nach dem Import)

## Stand 2026-11-30: im System
- Import per Application Designer (`tools/appdesigner/import.js`). Kontrolle per Re-Export: `CXSWAntrag05SS` und `CXJumpSS`
  sind in PMSCOFFER vorhanden, 32 Dialoge.
- `CXSWANTRAG` (itemid 489) zeigt per REST-PATCH auf `CXSWAntrag05SS`
  (`POST /maximo/oslc/os/CDUIOFF/_Q1hTV0FOVFJBRy9TRVQx`, Header `x-method-override: PATCH`, `patchtype: MERGE`,
  Body `{"presentationxml":"CXSWAntrag05SS"}`, Antwort 204).
- **Rücksetzen:** gleicher Aufruf mit `{"presentationxml":"CXSWAntrag05"}`. Das Original-Dialog bleibt in PMSCOFFER erhalten.
- Smoke-Test als `claudeai` (`OFFERS=CXSWANTRAG node tests/selfserve/selfserve-smoke.js`): Seite lädt ohne `pageerror`,
  sichtbar sind Beantragt von/für, Softwareauswahl, Details / Begründung, Gültig ab/bis, Lokale Installation, Tabelle
  „Add Building“, Anhänge und die Reiter „Bereits zugeordnete Lizenzen“ und „Reviews“. Es wurde nichts abgeschickt.
  Screenshot: `snapshots/selfserve/2026-11-30/CXSWANTRAG-02-angebot.png`.
- Analyzer `CXSSOFFERLIB` 1.0.4 bewertet CXSWANTRAG mit `worksInSelfServe=true`.
- Hinweis zur Schwelle: Getestet sind 3 Labels im ersten Reiter (Fehler) und 1 Label (kein Fehler). Zwei Labels sind nicht
  getestet. Die Analyzer-Regel `SECTION_LABEL_FIRST_TAB` meldet ab 2.

## Stand 2026-12-01
- **Software-Lookup mit Bildern läuft** über eine Anpassung der Self-Serve-App, siehe [apps/SELFSERVE/README.md](../../apps/SELFSERVE/README.md).
  Daten aus Script `CXSWLOOKUPIMG`. Getestet mit `tests/selfserve/cxswantrag-lookup.js`: Dialog mit Bildern, Auswahl
  setzt das Feld, `CDUICRUPDATE` antwortet 200, Bild erscheint unter dem Feld.
- **Link „Antrag Anforderungsmanagement“** wieder im Dialog (`CXSWAntrag05SS_anflink`), per Application Designer importiert
  (Importdatei = `apps/PMSCOFFER/PMSCOFFER-2026-12-01-vor-anflink.xml` mit ersetztem Dialog `CXSWAntrag05SS`; die Sicherung
  davor ist genau diese Datei), in Self Serve sichtbar.
- Optik: weiße Textboxen entfernt, Tabelle „Add Building“ weg, Reiter „Bereits zugeordnete Lizenzen“ zeigt die Lizenzen der
  Person aus „Beantragt für“ (Script `CXSWLICENSES`). Details in `apps/SELFSERVE/README.md`.
- 2026-12-02: „Lokale Installation auf folgendem System“ nur sichtbar und Pflicht bei „Lokale Installation“ = Yes
  (Self-Serve-Anpassung `CX_RULES`, Script `CXSWLOCALINST`, siehe `apps/SELFSERVE/README.md`).
- `bob`/`CTGRC2508E`: laut Andreas vermutlich offene Sessions, Standardstandort ist gesetzt.

## Offen
- **Ziel von `CXLAUNCH_ANFNEU`:** Kein Script, keine Sigoption, kein Launch-in-Context-Eintrag dieses Namens im System, kein
  Angebot zu „Anforderung“. Der Link führt deshalb vorerst auf die Self-Serve-Suche. Sobald das Zielangebot feststeht,
  `ANF_URL` in `tools/build-cxswantrag-dialog.py` auf `…/selfserve/index.html?_p=offering&value=<ITEMNUM>…` setzen.
- Felder `Gültig ab/bis` zeigen das Datumsformat `M/D/YY`, das Original hat `DATELOOKUP`. Prüfen, ob die Eingabe ankommt.
- Submit erzeugt einen SR. Im Test nie abgeschickt.
- Der Test lief als `claudeai`. Mit `bob` meldet Self Serve weiter `CTGRC2508E` (Ursache offen, siehe unten).

## Offene Sonderfrage: `bob` und `CTGRC2508E`
`CDUIDRAFTCR` lehnt `bob` ab, `claudeai` nicht. Beide haben gleiche Gruppen und `DEFSITE=BEDFORD`, `CXAIWHOAMI` zeigt für
`bob` `getInsertSite=BEDFORD`. Die Prüfung liegt in `com.ibm.ism.serviceportal.catalog.CDUICatalogRequestSet.createCR`
und ist von außen nicht lesbar. Arbeitsstand: mit `claudeai` testen, den Administrator fragen.
