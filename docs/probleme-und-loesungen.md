# Probleme und Lösungen bei der Migration nach Self Serve (Stand 2026-12-07)

Alle Probleme, die bei CXJUMP, CXSWANTRAG, CXLICOFF und CXFEA aufgetreten sind, mit Kurzbeschreibung der Behebung.

**Spalte „Art“:**
- **Produkt:** Verhalten von Maximo 9.2 / Self Serve selbst. Ein Angebot, das das betroffene Element nutzt, stößt
  auf jeden Fall darauf. Das ist unsere Einschätzung aus Code und Tests, von IBM nicht bestätigt (kein Case eröffnet).
- **Angebot:** Eigenheit unserer Dialoge oder Scripts, meist Webclient-Technik, die Self Serve nicht kennt.
- **Unsere Anpassung:** Fehler, den wir beim Umbau selbst eingebaut und wieder behoben haben.

Details stehen in den READMEs der Angebote (`offers/<ITEMNUM>/README.md`), in `apps/SELFSERVE/README.md` (Anpassungen 1 bis 8)
und in `docs/self-serve-dialog-parser.md`.

## Übergreifend (alle Angebote)

| # | Problem | Behebung | Art |
|---|---|---|---|
| 1 | Self Serve rendert nur einen Teil der Dialog-Elemente. `pushbutton`, `helpgrid`, eigene `mxevent`-Buttons, `tabledetails` u. a. werden ohne Meldung ignoriert. | Dialog-Kopie für Self Serve (`…SS`): `helpgrid` → `statictext`, Buttons durch Datenlogik oder App-Anpassung ersetzt | Produkt |
| 2 | Mehrere `<section label>` im ersten Reiter brechen die Seite ab (`reading 'label'`, Reiter nicht klickbar). | Labels durch fettes `statictext` ersetzt; Analyzer-Regel `SECTION_LABEL_FIRST_TAB` | Produkt |
| 3 | `statictext` mit Datenquelle ohne Beziehung (z. B. `MAXPROPVALUE`) lässt `CDUIDRAFTCR` scheitern (`relationship NULL`). | Element aus der Self-Serve-Kopie entfernt | Produkt |
| 4 | **ADDTOCARTSCRIPT wird in Self Serve nicht aufgerufen.** Auswertungen beim Absenden liefen nicht. | Script zusätzlich als `PMSCOFFERING.OFFSUBMITSCRIPT` eingetragen (Script `CXOFFSETSCRIPT`) | Produkt |
| 5 | `save()` im Prepopulation-Script speichert die Entwurfs-SR zu früh, sie bekommt keinen Warenkorb, Absenden scheitert mit `cr is null`. | `save()` entfernt | Produkt (im Webclient unschädlich) |
| 6 | Lehnt das Submit-Script ab, verwirft Self Serve den Entwurf. Der zweite Versuch scheitert mit „no Service Request to be submitted“. | Pflichtprüfung zusätzlich im Browser vor dem Senden (CXFEA) | Produkt |
| 7 | Der Browser schickt bei jeder Änderung die Flags hidden/required mit und überschreibt damit Serverwerte. Bedingte Pflichtfelder per Launch Point wirken nicht. | Regeln im Browser (`CX_RULES`) | Produkt |
| 8 | Ein Init-Launch-Point auf TICKETSPEC hat `CDUIDRAFTCR` gebrochen, ca. 10 Minuten lang ließ sich kein Angebot öffnen. | Launch Point deaktiviert, Logik in den Browser verlegt. Regel: keine Init-Launch-Points auf TICKETSPEC | Produkt |
| 9 | Datumsfelder zeigen nach jeder Änderung Tag und Jahr vertauscht (24.12.26 → 26.12.24, Picker auf 2024). Der Server bekommt das richtige Datum. | Serverantwort bekommt den Browser-Wert zurück (`cxKeepClientDates`) | Produkt |
| 10 | Schalter `ALLOWUSERATTACHMENTS` und `ALLOWFEEDBACK` am Angebot werden nicht ausgewertet. Anhänge und Reviews erscheinen immer. | Keine Änderung gewünscht. Je Angebot ausblendbar über `CX_OFFER_UI` | Produkt |
| 11 | Reiter „Offering Details“ ist immer da. Eigene Tabellen des Dialogs erscheinen dort als leere Tabelle „Add Building“ (Überschrift fest im Produkt). | Je Angebot ausblendbar (`CX_OFFER_UI`), bei CXSWANTRAG Tabelle aus dem Dialog entfernt | Produkt |
| 12 | Statictexts werden als Rich-Text-Editor mit weißer Box und 150 px Mindesthöhe angezeigt. Rechts bleibt viel Platz frei. | CSS in der App-Anpassung, Zwei-Spalten-Layout | Produkt (Optik) |
| 13 | Sigoptions am Dialog werden gegen App **SRMSSCTR** geprüft, nicht PMSCOFFER. Unbekannte Sigoption gilt als erlaubt. | Sigoptions in SRMSSCTR anlegen (Script `CXAIADDSIGOPT`) | Produkt |
| 14 | `HIDDEN` in PMSCITEMDIALOG und Sigoptions blenden Spezifikationen nicht aus. `allowaddtocart=false` blendet Submit nicht aus. | Offen (CXJUMP), akzeptiert | Produkt |
| 15 | Benutzer `bob` bekommt `CTGRC2508E` beim Öffnen, `claudeai` nicht. | Offen. Vermutung offene Sessions, nicht geprüft | unklar |
| 16 | Self Serve verwendet die Angebotsseite für alle Angebote weiter, Zustand bleibt stehen. Die CXLICOFF-Tabelle erschien bei CXJUMP und CXFEA. | Zustand beim Öffnen jedes Angebots zurücksetzen, Test `offer-switch.js` | Unsere Anpassung (Ursache Produktverhalten) |
| 17 | Build der App-Anpassung bricht bei unbekannten Attributen ab (z. B. `padding-top` an `button-group`). Das Publish-Tool meldet oft einen veralteten Build-Fehler. | Build-Log prüfen, Revision in `MAFAPPDATA` als Maßstab | Produkt (Werkzeug) |

## CXJUMP – Jump to Application

| # | Problem | Behebung | Art |
|---|---|---|---|
| J1 | Button mit eigenem `mxevent` (CXJUMPTOAPP) wird nicht angezeigt. | `statictext` mit HTML-Link `…/maximo/ui/?event=loadapp&value=<APP>` | Produkt |
| J2 | Ziel-App war im Script hart codiert. | Neues Assetattribute `CX_JUMP_APP` als Spezifikation, Parameter im Link | Angebot |
| J3 | Feld „Zielanwendung“ lässt sich nicht ausblenden (siehe 14), erscheint schreibgeschützt. | Akzeptiert | Produkt |
| J4 | Feld „Zielanwendung“ erschien doppelt (beschreibbar und schreibgeschützt mit „ASSET“), nachdem es zum Ausblenden zusätzlich in den Dialog gelegt wurde. | Feld wieder aus dem Dialog entfernt | Unsere Anpassung |
| J5 | Submit/Cancel sichtbar, Absenden erzeugt eine SR ohne Zweck. | Offen | Produkt |

## CXSWANTRAG – Software-Antrag

| # | Problem | Behebung | Art |
|---|---|---|---|
| S1 | Seite brach ab (siehe 2 und 3). | Dialog `CXSWAntrag05SS` | Produkt + Angebot |
| S2 | Eigener Lookup mit Bildern (LOOKUPS.xml) wird nicht unterstützt, Lookups werden zu Domain-Feldern. | App-Anpassung: eigener Auswahldialog mit Bildern (Script `CXSWLOOKUPIMG`) | Produkt |
| S3 | Link „Antrag Anforderungsmanagement“ war ein Webclient-Hyperlink. | `statictext` mit Link. Ziel-Angebot fehlt im Testsystem, führt auf die Suche | Angebot |
| S4 | Lizenztabelle im Reiter „Bereits zugeordnete Lizenzen“ blieb leer (siehe 11). | App-Anpassung mit Liste aus Script `CXSWLICENSES` | Produkt |
| S5 | „Lokale Installation auf folgendem System“ sollte nur bei Yes sichtbar und Pflicht sein (siehe 7). | `CX_RULES` im Browser, Script `CXSWLOCALINST` leert den Wert bei No | Produkt |
| S6 | Im Zwei-Spalten-Layout verschwand das bedingte Feld bzw. stand versetzt. | Leere Felder per Breite 0 statt `display:none`, Felder oben bündig | Unsere Anpassung |

## CXLICOFF – Jährliche Lizenzprüfung

| # | Problem | Behebung | Art |
|---|---|---|---|
| L1 | Tabellen und Buttons (Mark as Yes/No, Save and refresh) des Dialogs werden nicht angezeigt, Reiter leer. | App-Anpassung: Tabellen mit Mehrfachauswahl, Ja/Nein je Zeile, drei Buttons, Script `CXLICOFFAPI` | Produkt |
| L2 | Ja/Nein schlossen sich nicht aus. | Fehlende Attribut-Launch-Points CLYYES, CLYNO, CLNYES, CLNNO angelegt | Angebot (Installation unvollständig) |
| L3 | Absenden scheiterte mit `cr is null` (siehe 5). | `save()` in `CXLICOFFNEWSR` entfernt | Produkt |
| L4 | Auswertung beim Absenden lief nicht (siehe 4). | `OFFSUBMITSCRIPT = CXLICOFFSRCHANGES` | Produkt |
| L5 | Reiter „Details des Angebots“ mit „Add Building“ und Anhängen (siehe 11). | `CX_OFFER_UI` für CXLICOFF | Produkt |
| L6 | Nach Ausblenden des ersten Reiters öffnete ein Klick den falschen Reiter. | Versatz in `showSelectedTab` | Unsere Anpassung |
| L7 | CXLICOFF-Tabelle wanderte in andere Angebote (siehe 16). | Zustand zurücksetzen | Unsere Anpassung |

## CXFEA – Erstattungen und Auslagen

| # | Problem | Behebung | Art |
|---|---|---|---|
| F1 | Drei Felder ohne Beschriftung, Felder doppelt. Leistungsdatum war auf `ALNVALUE2` statt `DATEVALUE1` gebunden. | Dialog `CXFEASS` mit korrekten Bindungen | Angebot |
| F2 | `richtexteditor` wird nicht angezeigt. | `multilinetextbox` | Produkt |
| F3 | Positionstabelle und Button „Berechnen“ funktionieren nicht (siehe 1, 11). | App-Anpassung: Positionsliste mit Hinzufügen/Löschen, Summe automatisch (Script `CXFEAAPI`) | Produkt |
| F4 | Browser überschrieb die Summe mit dem alten Wert (siehe 7). | Summe im Browser aus der Antwort von `CXFEAAPI` setzen, Feld ausgeblendet | Produkt |
| F5 | Submit-Script lief nicht (siehe 4). | `OFFSUBMITSCRIPT = CXOFFFEA_SUBMIT` | Produkt |
| F6 | Zweites Absenden nach Ablehnung scheiterte (siehe 6). | Pflichtprüfung im Browser | Produkt |
| F7 | Datum vertauscht (siehe 9). | `cxKeepClientDates` | Produkt |
| F8 | Begründung fehlte in der Langbeschreibung: `SR.PMSCREPORTEDDETAILS` ist nicht persistent und im Submit-Script leer. | `CXOFFFEA_SUBMIT` 1.6 übernimmt die Begründung aus der Langbeschreibung | Produkt |
| F9 | Fokus sprang beim Tippen in Positionen auf „Position hinzufügen“. | Speichern erst nach Tipp-Pause, ohne Neuladen der Liste | Unsere Anpassung |
| F10 | Script nutzte Feld `COUNT`, die Tabelle hat `AMOUNT`. | Scripts korrigiert | Angebot |

## Empfehlung: Cases bei IBM

Reihenfolge nach Wirkung auf eine größere Migration. Jeder Case sollte die Maximo-Version (9.2, Self Serve aus dem Testsystem),
ein Minimalbeispiel (Angebot plus Dialog-XML oder Script) und den Netzwerkmitschnitt (`CDUI*`-Aufrufe) enthalten. Die
Testskripte unter `tests/selfserve/` liefern Mitschnitte und Screenshots.

| Prio | Case (Titelvorschlag) | Erwartet | Tatsächlich | Bezug | Workaround heute |
|---|---|---|---|---|---|
| 1 | Self Serve does not run the offering ADDTOCARTSCRIPT | ADDTOCARTSCRIPT läuft beim Absenden wie im Self-Service-Center | läuft nicht, nur OFFSUBMITSCRIPT | 4 | Script zusätzlich als OFFSUBMITSCRIPT |
| 1 | Date specification shows day and year swapped after CDUICRUPDATE | gewähltes Datum bleibt stehen | Antwort im Benutzer-Kurzformat wird als J/M/T gelesen (24.12.26 → 26.12.24) | 9 | App-Anpassung |
| 1 | Draft SR is lost when the submit validation script rejects | Entwurf bleibt, Benutzer korrigiert und sendet erneut | Entwurf weg, zweiter Versuch: „no Service Request to be submitted“ | 6 | Prüfung im Browser |
| 2 | `<section label>` in first tab breaks offering page | Seite rendert, Label als Überschrift | JS-Fehler `reading 'label'`, Reiter tot | 2 | Labels durch statictext ersetzen |
| 2 | Hidden/required set by server scripts is overwritten by the client | Serverwerte aus Launch Points gelten | Client schickt eigene Flags, Server übernimmt sie | 7 | Regeln im Browser |
| 2 | ALLOWUSERATTACHMENTS / ALLOWFEEDBACK not honoured | Anhänge bzw. Reviews ausgeblendet | immer sichtbar | 10 | App-Anpassung |
| 2 | Custom tables of the offering dialog not shown, fixed heading „Add Building“ | Tabelle mit Daten der Relationship und eigener Überschrift | leere Tabelle „Add Building“ im Reiter Offering Details | 11, L1, S4 | App-Anpassung |
| 2 | PMSCREPORTEDDETAILS empty in OFFSUBMITSCRIPT | Wert aus dem Dialog im Script lesbar | leer, steht nur in der Langbeschreibung | F8 | Script liest Langbeschreibung |
| 3 | HIDDEN in PMSCITEMDIALOG and sigoptions do not hide specifications; allowaddtocart=false does not hide Submit | Feld bzw. Submit ausgeblendet | sichtbar | 14, J3, J5 | keiner |
| 3 | statictext with datasrc without relationship breaks CDUIDRAFTCR | Text wird angezeigt oder ignoriert | `BMXAA4187E relationship NULL`, erster Reiter leer | 3 | Element entfernen |
| 3 | Documentation: supported dialog elements and script hooks in Self Serve | Liste, was aus Custom-Dialogen übernommen wird (Buttons, `mxevent`, `helpgrid`, `richtexteditor`, Lookups), und welche Scripts laufen | stilles Ignorieren, keine Meldung | 1, F2, S2 | eigene Analyse (`docs/self-serve-dialog-parser.md`) |

**Nicht als Case, erst selbst klären:**
- Problem 15 (`bob`, `CTGRC2508E`): erst offene Sessions und Benutzereinstellungen prüfen. Bleibt der Fehler, als Case mit Vergleich `bob`/`claudeai`.
- Problem 5 (`save()` in Prepopulation) und 8 (Init-Launch-Point auf TICKETSPEC): eher Hinweis an IBM bzw. Teil des Dokumentations-Cases, kein Fehler im engeren Sinn.
- Problem 16 und 17 betreffen unsere eigene App-Anpassung bzw. das Werkzeug, kein Case.

## Werkzeuge und Zugang (keine Angebotsprobleme)

| Problem | Behebung |
|---|---|
| Network Secret für den API-Key scheiterte („injection failed“). | Login per Playwright-Session, REST mit Session-Cookies (`tools/maximo-rest.js`) |
| Application configuration lieferte 403. | Host `appconfig.…` in der Cloud-Umgebung freigegeben |
| „Maximum number of sessions“ für `claudeai`. | `mxe.webclient.maxUISessionsPerHttpSession` deaktiviert (Andreas) |
| `claudeai` ohne Standardstandort, keine Spezifikationen (`CTGRC2508E`). | Standardstandort BEDFORD gesetzt |
| Upload-Dialog im Application Designer hing. | `input[type=file]` direkt setzen (`tools/appdesigner/import.js`) |
