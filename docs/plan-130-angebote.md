# Grober Plan: Migration von ~130 Angeboten nach Self Serve (Stand 2026-12-07)

Grundlage sind die Erfahrungen mit den 4 Pilot-Angeboten (`docs/probleme-und-loesungen.md`). Die Aufwände sind grobe
Schätzungen und hängen stark davon ab, wie viele Angebote eigene Logik haben. Das zeigt erst die Bestandsaufnahme (Phase 1).

## Kernidee

Nicht 130 Einzelprojekte, sondern **Muster**. Die Piloten haben gezeigt, dass sich die Probleme wiederholen
(Section-Labels, Buttons, ADDTOCART statt OFFSUBMIT, eigene Tabellen, Datumsfelder). Deshalb:

1. Alle Angebote automatisch analysieren und in Klassen einteilen.
2. Für jede Klasse eine Lösung bauen, die per Konfiguration statt per Einzelcode greift.
3. Die einfachen Klassen im Stapel umstellen, nur die Sonderfälle einzeln bauen.
4. Jedes Angebot automatisch testen.

## Erwartete Klassen

| Klasse | Merkmal | Lösung | Aufwand je Angebot |
|---|---|---|---|
| A | Standard- oder einfacher Custom-Dialog, keine Scripts | läuft unverändert oder mit automatischer Dialog-Korrektur | Minuten (nur Test) |
| B | Custom-Dialog mit Webclient-Elementen (Section-Labels, `helpgrid`, Hyperlinks, `richtexteditor`, Deeplinks) | automatisch erzeugte `…SS`-Kopie per Konverter | ca. 0,5 h inkl. Test |
| C | Scripts (Prepopulation, AddToCart, Attribut-Launch-Points) | OFFSUBMITSCRIPT setzen, `save()` aus Prepopulation entfernen, Init-Launch-Points prüfen | 1–2 h |
| D | Bedingte Felder, Ein-/Ausblenden, Pflicht abhängig von Werten | Konfiguration in `CX_RULES` | 1–2 h |
| E | Eigene Tabellen, Buttons, Massenaktionen, Berechnungen (wie CXLICOFF, CXFEA) | generische Tabellen-Komponente der App-Anpassung plus kleines REST-Script je Angebot | 1–3 Tage |
| F | Reine Absprung-Angebote (wie CXJUMP) | `statictext`-Link, Submit ausblenden über `CX_OFFER_UI` | ca. 1 h |

Annahme ohne Beleg: der größte Teil fällt in A bis D. Wenn mehr als etwa 15 Angebote in E landen, dominiert E den Aufwand.

## Phasen

### Phase 1: Bestandsaufnahme (ca. 1 Woche)
- `CXSSOFFERANALYZE` über alle Angebote laufen lassen, erweitert um: Scripts am Angebot (Prepop, AddToCart, Submit),
  Launch Points auf den Spec- und Tabellen-Objekten, eigene Tabellen, `mxevent`-Buttons, Lookups aus LOOKUPS.xml,
  Datumsfelder, Sigoptions.
- Ergebnis: Tabelle aller ~130 Angebote mit Klasse, Befunden und Nutzungshäufigkeit (Anzahl SRs im letzten Jahr).
- Mit dem Fachbereich klären: Welche Angebote werden noch gebraucht? Erfahrungsgemäß fällt ein Teil weg.

### Phase 2: Werkzeuge verallgemeinern (ca. 2–3 Wochen)
- **Dialog-Konverter:** aus `build-cxswantrag-dialog.py` und `build-cxfea-dialog.py` ein Werkzeug machen, das alle bekannten
  Muster der Probleme 1 bis 3 und F1/F2 automatisch umbaut und den Import in PMSCOFFER im Stapel erledigt.
- **Script-Umstellung:** Massenlauf für OFFSUBMITSCRIPT und `save()`-Prüfung, jeweils mit Dry-Run und Protokoll.
- **App-Anpassung konfigurierbar machen:** Heute steckt angebotsspezifischer Code darin (CXLICOFF, CXFEA). Ziel ist eine
  generische Tabellen-Komponente (Zeilen laden, bearbeiten, hinzufügen, löschen, Mehrfachauswahl, Aktionen), gesteuert über eine
  Konfiguration je Angebot. Dazu `CX_RULES` und `CX_OFFER_UI` als Daten, zum Beispiel in einer Maximo-Tabelle statt im Code,
  damit nicht jede Änderung ein Veröffentlichen der App braucht.
- **Produktfehler beheben, die alle betreffen:** Datumsfelder, Absenden nach Ablehnung, Schalter Anhänge/Feedback.

### Phase 3: Stapel-Migration A bis D, F (ca. 3–4 Wochen)
- In Paketen von 20 bis 30 Angeboten: konvertieren, importieren, Scripts umstellen, automatisch testen.
- **Automatischer Test je Angebot:** Angebot öffnen, keine JS-Fehler, alle Spezifikationen sichtbar, Pflichtfelder,
  Absenden erzeugt SR mit den erwarteten Werten. Daraus ein Bericht je Paket.
- Wechsel zwischen Angeboten in derselben Sitzung testen (Problem 15).

### Phase 4: Sonderfälle E (je nach Anzahl, ca. 1–3 Tage je Angebot)
- Je Angebot: Zielbild mit dem Fachbereich, kleines REST-Script, Konfiguration der Tabellen-Komponente, Abnahme.
- Wo möglich vereinfachen statt nachbauen (wie bei CXFEA: Summe automatisch statt Button).

### Phase 5: Abnahme und Rollout (ca. 2 Wochen)
- Fachliche Abnahme je Angebot oder Paket durch die Verantwortlichen.
- Transport ins Zielsystem: Dialoge (PMSCOFFER), Scripts und Launch Points per Migration Manager, Self-Serve-App per
  Application configuration (Quellen in `apps/SELFSERVE`). Vorher Testlauf in einer Abnahmeumgebung.
- Schulung der Pflegenden: Was geht in Self Serve nicht mehr (Liste der Produktprobleme), wie neue Angebote gebaut werden.

## Grobe Gesamtschätzung

| Szenario | Annahme | Aufwand |
|---|---|---|
| günstig | 80 % A–D, 10 Angebote E, 20 % fallen weg | ca. 10–12 Wochen |
| mittel | 70 % A–D, 20 Angebote E | ca. 14–16 Wochen |
| ungünstig | 40+ Angebote E | 20+ Wochen |

Mit KI-Unterstützung wie im Piloten sind vor allem Phase 1, 2 und 3 deutlich schneller. Fachliche Klärung und Abnahme
bleiben der Engpass.

## Vergleich: rein manuelle Umsetzung

„Manuell“ heißt hier: ein Maximo-Entwickler arbeitet ohne Analyse-Script, ohne Dialog-Konverter, ohne Massenläufe und ohne
automatische Tests. Jedes Angebot wird einzeln im Application Designer, in den Automatisierungsscripts und in der
Application configuration umgebaut und von Hand getestet. Die Werte sind grobe Schätzungen aus den Piloten, nicht gemessen.

### Aufwand je Angebot

| Klasse | Mit Werkzeugen (oben) | Manuell | Warum mehr |
|---|---|---|---|
| A | Minuten | ca. 1 h | Angebot öffnen, Spezifikationen und Absenden von Hand prüfen |
| B | ca. 0,5 h | 2–4 h | Dialog exportieren, XML von Hand umbauen, importieren, mehrfach nachbessern |
| C | 1–2 h | 3–5 h | Scripts lesen, Logik nach OFFSUBMITSCRIPT verschieben, `save()` finden, SR-Ergebnis prüfen |
| D | 1–2 h | 4–8 h | Bedingungen als JavaScript in der App-Anpassung je Angebot, jedes Mal veröffentlichen und testen |
| E | 1–3 Tage | 4–8 Tage | Tabelle, Buttons und REST-Script je Angebot einzeln, ohne generische Komponente |
| F | ca. 1 h | 2–3 h | wie B, plus Submit ausblenden |

Dazu kommen einmalige Aufwände, die auch manuell anfallen: die Self-Serve-Interna verstehen (in den Piloten der größte
Teil der Zeit), die App-Anpassung aufsetzen und die Abnahme. Allein die 4 Piloten hätten manuell schätzungsweise
4–6 Wochen gedauert statt gut einer Woche.

### Gesamtschätzung manuell (eine Person)

Beispielrechnung für das mittlere Szenario (130 Angebote, 20 in E, Rest grob A 30, B 40, C 20, D 15, F 5):

| Block | Rechnung | Stunden |
|---|---|---|
| Bestandsaufnahme von Hand | 130 × ca. 1 h | ca. 130 |
| Einarbeitung Self Serve, App-Anpassung aufsetzen | einmalig 4–5 Wochen | ca. 180 |
| A, B, C, D, F | 30×1 + 40×3 + 20×4 + 15×6 + 5×2,5 | ca. 330 |
| E | 20 × ca. 6 Tage | ca. 960 |
| Abnahme, Transport, Schulung | wie Phase 5, etwas mehr Nacharbeit | ca. 100 |
| **Summe** | | **ca. 1.700 h, rund 42 Personenwochen** |

| Szenario | Mit Werkzeugen (oben) | Manuell |
|---|---|---|
| günstig | ca. 10–12 Wochen | ca. 25–30 Wochen |
| mittel | ca. 14–16 Wochen | ca. 40–45 Wochen |
| ungünstig | 20+ Wochen | 60+ Wochen |

Der Unterschied kommt vor allem aus drei Stellen: Klasse E ohne generische Tabellen-Komponente, die Bestandsaufnahme ohne
Analyse-Script und die Tests. Der letzte Punkt wirkt auch nach dem Projekt: Nach jedem Maximo- oder Self-Serve-Update müssten
ohne Testsuite alle Angebote von Hand geprüft werden, bei 130 Angeboten ca. 1–2 Wochen je Update.

Mehrere Personen verkürzen die Laufzeit, aber nicht den Aufwand. Klasse E und die fachliche Abnahme lassen sich nur
begrenzt parallelisieren.

## Risiken und offene Punkte

- **Produktlücken bei IBM melden:** ADDTOCART wird nicht aufgerufen, Datum vertauscht, Schalter Anhänge/Feedback,
  `HIDDEN`/Sigoptions ohne Wirkung, Entwurf nach Ablehnung weg. Mit IBM-Fixes fallen Teile der App-Anpassung weg.
- **Updates von Maximo/Self Serve:** Die App-Anpassung hängt an internen Namen (`OfferingController`, IDs wie `bv2k3`, `q9p4w`).
  Nach jedem Update muss die Testsuite laufen. Je weniger Anpassung, desto geringer das Risiko.
- **Benutzer und Rechte:** Vor dem Rollout mit echten Benutzern testen (Standardstandort, Rechte auf SRMSSCTR, offene Sessions).
- **Webclient parallel:** Solange das Self-Service-Center noch genutzt wird, müssen Original-Dialoge und Scripts weiter
  funktionieren. Deshalb immer `…SS`-Kopien, Original unverändert.
- **Testdaten:** Für Angebote mit Daten-Prepopulation (wie CXLICOFF) braucht es Testdaten je Benutzer.
