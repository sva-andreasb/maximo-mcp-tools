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
| Eigene Lookups aus LOOKUPS.xml (z. B. Bilder im Lookup) | vermutlich nein, nur Standard-Lookup der Domain | offen, im ersten Umbau prüfen |
| Langbeschreibung | bis 9.2-Fix auf 255 Zeichen begrenzt | DT454189 |

Self-Service-Center ist in 9.2 abgekündigt, eine Rückfallebene gibt es also nicht.

## Leitlinien für alle Angebote

1. **Logik vom Button auf die Daten verlagern.** Was heute ein Button auslöst, läuft künftig über
   Attribut-Launch-Points (Aktion bei Feldänderung), Prepopulation oder AddToCart-Script. Das funktioniert
   in Self Serve und weiterhin im Webclient.
2. **Custom-Dialog behalten, aber entschlacken.** Nur Elemente, die Self Serve rendert: Reiter, Sections,
   Textfelder, Static Text, Tabellen. Webclient-Buttons, eigene Lookups und HTML-Labels raus oder ersetzen.
   Ein fehlerhaftes Element kann die ganze Seite blockieren (CXSWANTRAG).
3. **Self-Serve-App (MAF) nur anpassen, wo es ohne nicht geht.** Für MAF-Konfiguration fehlen `claudeai`
   heute die Rechte (403 auf `graphite/MAFCONFIG`).
4. **Jede Änderung per Script und Dry-Run**, Quelltext in `scripts/autoscripts/`, Abnahme per Playwright
   (Testfälle in `docs/soll-ablauf-self-serve.md`).

## CXJUMP – Jump to Application

**Zweck:** Angebot ist nur auffindbar und führt in eine Zielanwendung (Beispiel ASSET, sonst je Angebot konfiguriert).

**Zielbild:**
- Auf der Angebotsseite steht ein deutlich sichtbarer **Link „Zur Anwendung springen“** statt des Buttons.
  Umsetzung als Static Text mit Parameter (Ziel-URL aus einem Feld des Angebots, z. B. ASSET), oder als
  Link in der Angebotsbeschreibung.
- Ziel-URL im 9.2-Format: `…/maximo/ui/?event=loadapp&value=<APP>` (öffnet in der Manage-Shell).
- Die Zielanwendung kommt aus einem Feld am Angebot, nicht hart codiert (Wunsch aus der Beschreibung).
- Submit/Warenkorb werden für dieses Angebot ausgeblendet oder sind folgenlos (kein SR erzeugen).
- Script CXJUMPTOAPP bleibt nur für den Webclient, Self Serve braucht kein Script.

**Abnahme:** Angebot suchen, öffnen, Link anklicken, ASSET öffnet sich. Kein SR entsteht.

**Offen:** Welches Angebotsfeld soll die Ziel-App halten? Muss das Öffnen im selben Tab passieren?

## CXSWANTRAG – Software-Antrag

**Zweck:** Software aus dem Softwarekatalog (TLOAMSOFTWARE) beantragen, Auswahl mit Bild.

**Zielbild:**
- Seite lädt ohne Fehler. Reiter **„Antragsdaten“** zeigt Beantragt von/für und die 5 Spezifikationen in der
  Reihenfolge Gültig ab, Gültig bis, PC-Name, Software, Lokale Installation (Ja/Nein, Domain CXYESNO).
- **Software** ist ein Lookup auf die Table-Domain CXSWLOOKUP (nur Software mit Bild), Übernahme von SWNAME.
- Reiter **„Bereits zugeordnete Lizenzen“** zeigt die Lizenzen der betroffenen Person (läuft schon teilweise).
- **Bild:** Stufe 1 zeigt das Bild der gewählten Software unterhalb des Feldes an (Record Image bzw.
  Bild-URL aus IMGLIB). Stufe 2, falls gewünscht: Bilder direkt im Lookup über eine Anpassung der Self-Serve-App.
- Absenden erzeugt einen SR mit allen Spezifikationen, Workflow wie bisher.

**Umbau:** Dialog CXSWAntrag05 auf unterstützte Elemente kürzen (eigenen Lookup `cxswcatlookup4`,
`multiparttextbox`, HTML-Labels und Button CXLAUNCH_ANFNEU prüfen und entfernen), Element für Element
gegen den JS-Fehler `reading 'label'` testen.

**Abnahme:** Testfälle 1 bis 3 aus dem Soll-Ablauf, plus „Seite lädt ohne Fehler“.

**Offen:** Reicht Bild nach Auswahl (Stufe 1) oder müssen die Bilder im Lookup selbst erscheinen?
Der Link „Antrag Anforderungsmanagement“ (CXLAUNCH_ANFNEU) wird wie bei CXJUMP zu einem Link.

## CXLICOFF – Jährliche Lizenzprüfung

**Zweck:** Führungskraft bewertet alle Lizenzzuordnungen ihrer Einheit mit Ja/Nein, Ergebnis geht per SR zurück.

**Zielbild:**
- Beim Öffnen füllt die Prepopulation **CXLICOFFNEWSR** die Tabellen aus CXLICDATA der betroffenen Person.
- Reiter **„Marked as Yes or unworked“** und **„Marked as No“** zeigen je eine Tabelle mit Beschreibung und
  den Schaltern **Ja** und **Nein** (Checkbox je Zeile, editierbar).
- **Exklusivität** Ja/Nein serverseitig über die vorhandenen Attribut-Launch-Points von CXLICOFFBUTTONCHECK
  (die Launch Points fehlen heute im System und werden angelegt).
- **Massenaktion** ohne Button: Spezifikation „Alle offenen Zeilen setzen auf“ (Ja/Nein) mit Attribut-Launch-Point,
  der die Zeilen der Tabelle setzt. Markierung einzelner Zeilen für die Massenaktion entfällt in Stufe 1.
- **„Save and Refresh“ entfällt.** Das Verschieben zwischen den Tabellen passiert beim Absenden;
  wer zwischenspeichern will, nutzt den Warenkorb bzw. Entwurf von Self Serve (prüfen).
- Absenden: AddToCart **CXLICOFFSRCHANGES** schreibt die Änderungsliste in die Langbeschreibung und
  aktualisiert CXLICDATA, SR in Status APPR. Langbeschreibung > 255 Zeichen muss funktionieren (DT454189).
- Hunderte Zeilen müssen bedienbar bleiben (Tabelle mit Paging und Filter).

**Abnahme:** Testfälle 1 bis 5 aus dem Soll-Ablauf. Testdaten: `claudeai` hat heute keine Einträge in CXLICDATA,
also entweder Demo-Einträge für die Person von `claudeai` anlegen oder als WILSON testen.

**Offen:** Ist die Massenaktion über ein Feld akzeptabel, oder braucht es echte Zeilenauswahl
(dann MAF-Anpassung)? Wird die Delegation (dritte Tabelle CXLICOFF_DELE) im Demo gebraucht?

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

**Offen:** Ist automatische Berechnung statt Button in Ordnung? Kommen in Self Serve hochgeladene Anhänge
schon vor dem AddToCart am SR an (sonst schlägt die Anhang-Prüfung immer fehl)?

## Reihenfolge und erster Schritt je Angebot

1. **CXJUMP:** Link statt Button. Klein, zeigt, ob Static Text mit Parametern in Self Serve funktioniert.
2. **CXSWANTRAG:** Dialog reparieren, bis die Seite lädt und die Specs erscheinen. Danach Bildfrage.
3. **CXLICOFF:** Launch Points anlegen, Testdaten, Prepopulation in Self Serve prüfen, dann Tabellen und Massenaktion.
4. **CXFEA:** Labels, Tabelle, automatische Summe, Pflichtprüfungen.

## Entscheidungen von Andreas nötig
1. CXJUMP: Feld für die Ziel-App am Angebot.
2. CXSWANTRAG: Bild nach Auswahl genügt, oder Bilder im Lookup?
3. CXLICOFF: Massenaktion über ein Feld statt Zeilenauswahl, „Save and Refresh“ entfällt.
4. CXFEA: Summe automatisch statt Button.
5. Rechte für `claudeai` auf MAF-Konfiguration, falls eine Self-Serve-Anpassung nötig wird.
