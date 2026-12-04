# Zielbilder der 4 Angebote in Self Serve (Maximo 9.2)

Stand: 2026-11-30, Entwurf zur Abstimmung mit Andreas.
Grundlagen: `offers/<ITEMNUM>/original/` (Beschreibung, Scripts, Dialoge), Videos, Smoke-Test
(`docs/smoke-test-self-serve-2026-11-30.md`) und die Release Notes Maximo IT 9.1/9.2.

## Was Self Serve kann (Stand der Erkenntnisse)

| Baustein | Self Serve | Beleg |
|---|---|---|
| Custom-Präsentation (Dialog aus PMSCOFFER) | wird **teilweise** gerendert: Reiter, Tabellen, Textfelder, Static Text | Smoke-Test; Fixes DT392850, DT394590, DT444462, DT444463 |
| Spezifikationen (Attribute, ALN/Datum/Domain/Table-Domain) | ja | Smoke-Test CXFEA; Fixes DT442581, DT448154 |
| Eigene Tabellen (`PmScComplexItemSet`) | ja, inkl. Daten erfassen (Fix 9.1) | DT394590 „Unable to add data to custom table“ |
| Prepopulation-Script | ja (Fix 9.1.51) | DT461423 |
| AddToCart-/Validierungs-Scripts, Attribut-Launch-Points | ja, serverseitig | DT442889, Verhalten der MBO-Ebene |
| Anhänge | ja (eigener Bereich „Add Attachment“) | Smoke-Test, DT459473 |
| Conditional Sigoptions | ja (Fix 9.1) | DT423776 |
| Buttons mit eigenem `mxevent` (CXJUMPTOAPP, CXCALC, CXLICOFF*) | **nein**, werden nicht angezeigt | Smoke-Test |
| Webclient-Logik (`service.webclientsession()`, `WebClientEvent`, Beans) | **nein** | Architektur von Self Serve (MAF/OSLC) |
| Eigene Lookups aus LOOKUPS.xml (z. B. Bilder im Lookup) | nein im Standard; **ja mit Anpassung der Self-Serve-App** (erledigt für CXSWANTRAG) | `apps/SELFSERVE/README.md` |
| Langbeschreibung | bis 9.2-Fix auf 255 Zeichen begrenzt | DT454189 |

Self-Service-Center ist in 9.2 abgekündigt, eine Rückfallebene gibt es also nicht.

## Leitlinien für alle Angebote

1. **Logik vom Button auf die Daten verlagern.** Was heute ein Button auslöst, läuft künftig über
   Attribut-Launch-Points (Aktion bei Feldänderung), Prepopulation oder AddToCart-Script. Das funktioniert
   in Self Serve und weiterhin im Webclient.
2. **Custom-Dialog behalten, aber entschlacken.** Nur Elemente, die Self Serve rendert: Reiter, Sections,
   Textfelder, Static Text, Tabellen. Webclient-Buttons, eigene Lookups und HTML-Labels raus oder ersetzen.
   Ein fehlerhaftes Element kann die ganze Seite blockieren (CXSWANTRAG).
3. **Self-Serve-App (MAF) nur anpassen, wo es ohne nicht geht.** Weg: Application configuration
   (Host `appconfig.…`), siehe `apps/SELFSERVE/README.md`.
4. **Jede Änderung per Script und Dry-Run**, Quelltext in `scripts/autoscripts/`, Abnahme per Playwright
   (Testfälle in `docs/soll-ablauf-self-serve.md`).

## CXJUMP – Jump to Application

**Zweck:** Angebot ist nur auffindbar und führt in eine Zielanwendung (Beispiel ASSET, sonst je Angebot konfiguriert).

**Zielbild:**
- Auf der Angebotsseite steht ein deutlich sichtbarer **Link „Zur Anwendung springen“** statt des Buttons.
  Umsetzung als Static Text mit Parameter (Ziel-URL aus einem Feld des Angebots, z. B. ASSET), oder als
  Link in der Angebotsbeschreibung.
- Ziel-URL im 9.2-Format: `…/maximo/ui/?event=loadapp&value=<APP>` (öffnet in der Manage-Shell).
- Die Zielanwendung kommt aus einem **neuen Assetattribute** (Vorschlag `CX_JUMP_APP`, Vorgabe ASSET) als
  Spezifikation am Angebot, nicht hart codiert. Im Ursprungssystem gibt es dafür ein Extrafeld an PMSCOFFERING;
  Andreas ist mit dem Assetattribute einverstanden (2026-11-30).
- Submit/Warenkorb werden für dieses Angebot ausgeblendet oder sind folgenlos (kein SR erzeugen).
- Script CXJUMPTOAPP bleibt nur für den Webclient, Self Serve braucht kein Script.

**Abnahme:** Angebot suchen, öffnen, Link anklicken, ASSET öffnet sich. Kein SR entsteht.

**Entschieden (2026-11-30):** Ziel-App als neues Assetattribute. **Offen:** Öffnen im selben oder neuen Tab.

## CXSWANTRAG – Software-Antrag

**Zweck:** Software aus dem Softwarekatalog (TLOAMSOFTWARE) beantragen, Auswahl mit Bild.

**Zielbild:**
- Seite lädt ohne Fehler. Reiter **„Antragsdaten“** zeigt Beantragt von/für und die 5 Spezifikationen in der
  Reihenfolge Gültig ab, Gültig bis, PC-Name, Software, Lokale Installation (Ja/Nein, Domain CXYESNO).
- **Software** ist ein Lookup auf die Table-Domain CXSWLOOKUP (nur Software mit Bild), Übernahme von SWNAME.
- Reiter **„Bereits zugeordnete Lizenzen“** zeigt die Lizenzen der betroffenen Person (läuft schon teilweise).
- **Bild im Lookup (entschieden 2026-11-30):** Die Bilder müssen schon in der Auswahl erscheinen. Das geht
  voraussichtlich nur über eine Anpassung der Self-Serve-App (MAF): Lookup mit Bildspalte, Daten aus TLOAMSOFTWARE
  plus IMGLIB über OSLC. Zusätzlich das Bild der gewählten Software unter dem Feld.
- Absenden erzeugt einen SR mit allen Spezifikationen, Workflow wie bisher.

**Umbau (erledigt 2026-11-30):** Dialog `CXSWAntrag05SS` ersetzt `CXSWAntrag05`. Ursache des JS-Fehlers waren die
Section-Labels im ersten Reiter, nicht `helpgrid` oder der Button (siehe `offers/CXSWANTRAG/README.md`). Offen sind
Software-Lookup mit Bild, Datumsfelder und das Ziel von CXLAUNCH_ANFNEU.

**Abnahme:** Testfälle 1 bis 3 aus dem Soll-Ablauf, plus „Seite lädt ohne Fehler“.

Der Link „Antrag Anforderungsmanagement“ (CXLAUNCH_ANFNEU) wird wie bei CXJUMP zu einem Link.

## CXLICOFF – Jährliche Lizenzprüfung

**Zweck:** Führungskraft bewertet alle Lizenzzuordnungen ihrer Einheit mit Ja/Nein, Ergebnis geht per SR zurück.

**Zielbild:**
- Beim Öffnen füllt die Prepopulation **CXLICOFFNEWSR** die Tabellen aus CXLICDATA der betroffenen Person.
- Reiter **„Marked as Yes or unworked“** und **„Marked as No“** zeigen je eine Tabelle mit Beschreibung und
  den Schaltern **Ja** und **Nein** (Checkbox je Zeile, editierbar).
- **Exklusivität** Ja/Nein serverseitig über die vorhandenen Attribut-Launch-Points von CXLICOFFBUTTONCHECK
  (die Launch Points fehlen heute im System und werden angelegt).
- **Massenaktion mit Zeilenauswahl (entschieden 2026-11-30):** Zeilen markieren und „Mark as Yes“/„Mark as No“
  muss erhalten bleiben; ein Ersatz über ein Feld ist nicht akzeptiert. Umsetzung voraussichtlich als Anpassung
  der Self-Serve-App (MAF): Tabelle mit Mehrfachauswahl und zwei Buttons, die ein Automation Script
  (REST-Fassade, Basis `CXLICOFFAPI`) mit den markierten Zeilen aufrufen.
- **„Save and Refresh“** bleibt vorerst Teil des Zielbilds (gleicher Weg: Button in MAF, Script verschiebt Nein-Zeilen
  und speichert). Ob Self Serve einen Entwurf zwischenspeichert, wird geprüft.
- Absenden: AddToCart **CXLICOFFSRCHANGES** schreibt die Änderungsliste in die Langbeschreibung und
  aktualisiert CXLICDATA, SR in Status APPR. Langbeschreibung > 255 Zeichen muss funktionieren (DT454189).
- Hunderte Zeilen müssen bedienbar bleiben (Tabelle mit Paging und Filter).

**Abnahme:** Testfälle 1 bis 5 aus dem Soll-Ablauf. Testdaten: `claudeai` hat heute keine Einträge in CXLICDATA,
also entweder Demo-Einträge für die Person von `claudeai` anlegen oder als WILSON testen.

**Offen:** Wird die Delegation (dritte Tabelle CXLICOFF_DELE) im Demo gebraucht?

**Umgesetzt (2026-12-03):** Tabellen mit Mehrfachauswahl und den drei Buttons als Self-Serve-Anpassung, Auswertung über
`OFFSUBMITSCRIPT` (Self Serve ruft das ADDTOCARTSCRIPT nicht auf). Details: `offers/CXLICOFF/README.md`.

## CXFEA – Erstattungen und Auslagen

**Zweck:** Auslagen mit Positionen und Belegen erfassen, Summe berechnen, Genehmigung durch Vorgesetzte.

**Zielbild:**
- Kopf: Telefon, E-Mail, IBAN, BIC (vorbelegt per Prepopulation, wo möglich), Typ, Rechnungsnummer,
  Leistungsdatum, USt-ID. **Alle Felder beschriftet** (heute 3 Felder ohne Label).
- **Positionstabelle CXEXPENSES** editierbar: Anzahl (AMOUNT), Beschreibung, Brutto-Preis, Zeilen hinzufügen und löschen.
- **„Berechnen“ entfällt als Button.** Die Gesamtsumme (CXFEA_GESAMTBRUTTO) wird automatisch neu berechnet,
  sobald eine Position geändert wird (Attribut-Launch-Point auf CXEXPENSES.AMOUNT/PRICE, Logik aus
  CXOFFFEA_CALCULATE). Das Feld ist schreibgeschützt. CXOFFFEA_SUBMIT rechnet beim Absenden zur Sicherheit nach.
- **Begründung** (Langbeschreibung) Pflicht, **mindestens 1 Anhang** Pflicht. Fehlermeldungen aus
  CXOFFFEA_SUBMIT erscheinen in Self Serve beim Absenden.
- Absenden erzeugt SR mit HTML-Tabelle der Positionen in der Beschreibung.

**Abnahme:** Testfälle 1 bis 5 aus dem Soll-Ablauf, zusätzlich „Summe aktualisiert sich nach Änderung einer Position“.

**Hinweis (2026-12-03):** Self Serve ruft ADDTOCARTSCRIPT nicht auf, CXOFFFEA_SUBMIT muss zusätzlich als `OFFSUBMITSCRIPT` eingetragen werden.

**Entschieden (2026-11-30):** automatische Berechnung statt Button. **Offen:** Kommen in Self Serve hochgeladene Anhänge
schon vor dem AddToCart am SR an (sonst schlägt die Anhang-Prüfung immer fehl)?

**Umgesetzt (2026-12-04):** Dialog `CXFEASS` (Rechnungsnummer, Leistungsdatum, Begründung, Anhänge), Positionsliste mit
automatischer Summe als Self-Serve-Anpassung 7 (Script `CXFEAAPI`), `OFFSUBMITSCRIPT = CXOFFFEA_SUBMIT`. Die Kopf-Felder
Telefon, E-Mail, IBAN, BIC, Typ und USt-ID werden nicht gebaut. Die Summe läuft über `CXFEAAPI` statt über Launch Points.
**Nicht abgenommen:** Absenden mit Anhang bis zur angelegten SR. Stand, Beobachtungen und offene Punkte: `offers/CXFEA/README.md`.

## Reihenfolge und erster Schritt je Angebot

1. **CXJUMP:** Link statt Button. Klein, zeigt, ob Static Text mit Parametern in Self Serve funktioniert.
2. **CXSWANTRAG:** Dialog reparieren, bis die Seite lädt und die Specs erscheinen. Danach Bildfrage.
3. **CXLICOFF:** Launch Points anlegen, Testdaten, Prepopulation in Self Serve prüfen, dann Tabellen und Massenaktion.
4. **CXFEA:** Labels, Tabelle, automatische Summe, Pflichtprüfungen.

## Entscheidungen von Andreas (2026-11-30)
1. CXJUMP: Ziel-App als neues Assetattribute (im Ursprungssystem Extrafeld an PMSCOFFERING).
2. CXSWANTRAG: Bilder müssen im Lookup erscheinen.
3. CXLICOFF: Massenaktion über ein Feld abgelehnt, Zeilenauswahl mit Buttons bleibt.
4. CXFEA: Summe automatisch statt Button, einverstanden.

Folge: CXSWANTRAG und CXLICOFF brauchen eine Anpassung der Self-Serve-App (MAF). Der Zugang über Application configuration
funktioniert seit 2026-12-01 (der 403 war nur der gesperrte Host `appconfig.…`); CXSWANTRAG-Lookup mit Bildern ist umgesetzt.
