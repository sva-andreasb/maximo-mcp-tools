# Soll-Ablauf und Testfälle für Self Serve (Maximo 9.2)

Stand: 2026-11-30. Grundlage: `offers/<ITEMNUM>/original/beschreibung.md` und die Videos in den
Projektdateien (`videos/`). Die Videos zeigen jeweils zuerst das Original im Self-Service-Center
(Maximo 9.0/9.1, Webclient-Dialog in PMSCOFFER) und danach den Nachbau im Basissystem.
Ziel: In Self Serve (Role-Based Application, MAF) soll sich jedes Angebot fachlich gleich verhalten.

| Angebot | Video | Länge | Kernmechanik, die in Self Serve fehlen kann |
|---|---|---|---|
| CXJUMP | 2026-06-24_13h02_53.mp4 | 0:38 | Button im Custom-Dialog ruft Script, Script wechselt per `WebClientEvent changeapp` nach ASSET |
| CXLICOFF | 2026-06-22_11h33_19.mp4 | 1:42 | 2 Tabellen (TODO/DONE), Ja/Nein-Schalter je Zeile, Massenaktion, „Save and Refresh“, Prepopulation + AddToCart |
| CXSWANTRAG | 2026-06-23_14h59_52.mp4 | 2:46 | Lookup auf TLOAMSOFTWARE mit Bild (IMGLIB, 32x32), Domain CXSWLOOKUP |
| CXFEA | 2026-06-29_10h43_21.mp4 | 4:01 | Positions-Tabelle CXEXPENSES, Button „Berechnen“ (CXCALC), Pflicht-Anhang + Begründung im AddToCart |

Alle vier nutzen heute PRESENTATIONTYPE Custom mit Webclient-Dialog. Self Serve rendert keine
Webclient-Dialoge und keine Webclient-Beans; `service.webclientsession()` ist dort `None`.
Das ist die Hauptursache, die der Test bestätigen soll.

## CXJUMP (Jump to Application)
Soll (Video): Angebot öffnen, Dialog zeigt nur Bild, Name und den Button „Zur Anwendung springen“
(o. ä.), Klick öffnet die Anwendung ASSET.
Testfälle Self Serve:
1. Angebot über Katalog/Suche auffindbar.
2. Detailseite zeigt einen Button oder Link zur Zielanwendung.
3. Klick öffnet ASSET (bzw. Ziel aus Angebotsfeld). Erwartetes Ist: kein Button, weil Custom-Dialog
   nicht gerendert wird; Script würde „No WebClientSession found“ loggen.

## CXLICOFF (Lizenzprüfung)
Soll (Video/Doku): Dialog „LicOff Demo“, Reiter „Marked as Yes or unworked“ und „Marked as No“.
Je Zeile Schalter Ja/Nein, gegenseitig exklusiv. Zeilen markieren + „Mark as Yes“/„Mark as No“.
„Save and Refresh“ verschiebt Nein-Zeilen in die zweite Tabelle. „Request übergeben“ erzeugt SR
(Status APPR) mit Änderungsliste in der Langbeschreibung, CXLICDATA aktualisiert.
Testfälle Self Serve (als MAXADMIN und WILSON, je 6 Demo-Einträge):
1. Angebot öffnen: Prepopulation CXLICOFFNEWSR läuft, Einträge sichtbar.
2. Einzelzeile Ja/Nein setzen, Exklusivität prüfen.
3. Massenaktion über markierte Zeilen.
4. Zwischenspeichern/Verschieben.
5. Absenden: SR mit Beschreibung, CXLICDATA YES/NO gesetzt.

## CXSWANTRAG (Software-Antrag)
Soll: Felder Gültig ab, Gültig bis, PC-Name, Software (Lookup mit Bildern), Lokale Installation (Ja/Nein).
Testfälle Self Serve:
1. Alle 5 Spezifikationen in der Reihenfolge GAB, GBIS, ASSET, SWNAME, LOCAL sichtbar.
2. Lookup Software zeigt nur Einträge mit Bild (Domain CXSWLOOKUP) und das Bild selbst.
3. Auswahl übernimmt SWNAME; Absenden erzeugt SR mit Spezifikationen.
Erwartetes Ist: Felder als Standardspezifikationen vermutlich sichtbar, Lookup ohne Bilder.

## CXFEA (Refund and Expenses)
Soll: Rechnungsnummer, Leistungsdatum, Tabelle mit Positionen (Anzahl/AMOUNT, Beschreibung, Preis),
Button „Berechnen“ schreibt Summe in CXFEA_GESAMTBRUTTO/GERMANBRUTTO, Begründung (Langbeschreibung),
mindestens 1 Anhang. Ohne Begründung oder Anhang Fehlermeldung beim Absenden.
Testfälle Self Serve:
1. Kopf-Felder sichtbar und befüllbar.
2. Positionen erfassen (Tabelle CXEXPENSES) – erwartetes Ist: fehlt in Self Serve.
3. Summe berechnen – erwartetes Ist: kein Button.
4. Absenden ohne Anhang/Begründung liefert Fehlermeldung aus CXOFFFEA_SUBMIT.
5. Absenden vollständig: SR mit HTML-Tabelle in der Beschreibung.

## Durchführung
Automatisiert mit `tests/selfserve/selfserve-smoke.js` (Playwright, Node). Benötigt:
`SELFSERVE_URL`, `MAXIMO_SS_USER`, `MAXIMO_SS_PASSWORD` als Umgebungsvariablen.
Ergebnis: Screenshots je Angebot unter `snapshots/selfserve/<datum>/`, Befund in diesem Dokument.

**Blocker 2026-11-30:** Aus der Cloud-Sitzung liefert jede Anfrage an den Host HTTP 502
`injection failed` vom Proxy, auch die Login-Seite ohne eigenen Header. Damit sind weder REST
noch Browser-Tests möglich, bis das Network Secret korrigiert oder entfernt ist. In beiden
Umgebungen (*Default*, *maximo-mcp-tools*) ist laut Umgebungs-API kein Network Secret hinterlegt.
