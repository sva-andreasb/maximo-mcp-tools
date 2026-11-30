# Smoke-Test Self Serve, 2026-11-30

Lauf: `node tests/selfserve/selfserve-smoke.js` als Benutzer `claudeai`, Ergebnis unter
`snapshots/selfserve/2026-11-30/` (Screenshot, sichtbarer Text, Liste der Bedienelemente je Angebot,
`summary.json`, `log.txt`). Es wurde nichts abgeschickt.
Vergleichsbasis: `docs/soll-ablauf-self-serve.md` und Standbilder aus den Videos in den Projektdateien.

## Voraussetzungen, die erst hergestellt werden mussten
1. **Netzwerk:** Der MAS-Login braucht neben `gtmdemo.manage.…` drei weitere Hosts. In Umgebung
   *Default* freigegeben: `gtmdemo.home.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com` (Redirect),
   `auth.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com` (OIDC-Login),
   `api.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com` (Profil/Masthead; ohne ihn bleibt Self Serve beim Laden stehen).
2. **Standard-Standort:** `claudeai` hatte keinen. Self Serve zeigt dann auf jeder Angebotsseite
   `CTGRC2508E - You currently have no default site` und rendert keine Spezifikationen.
   Gesetzt über Webclient, Profil > Default Information: Default insert site = **BEDFORD**.
3. **Login-Selektoren:** Die MAS-Loginseite hat keine `name`/`id`-Attribute mehr; das Script nutzt jetzt
   Placeholder („Enter your username/password“) und den Button „Log in“.

## Ergebnis je Angebot

Alle vier Angebote werden über die Suche (Typ *Offerings*) mit genau 1 Treffer gefunden und lassen sich öffnen.
Self Serve übernimmt aus dem Custom-Dialog (PRESENTATIONXML) offenbar die **Reiter** und **Tabellen**,
aber nicht Buttons, Beans oder Webclient-Logik. Tabellen erscheinen mit der Überschrift „Add Building“
(Standardtext von Self Serve, nicht aus unseren Daten).

| Angebot | Soll (Video/Doku) | Ist in Self Serve | Bewertung |
|---|---|---|---|
| CXJUMP | Button „Zur Anwendung springen“, öffnet ASSET | Nur Kopf, Anhang, Cancel/Submit. Kein Button. | wie erwartet, fehlt komplett |
| CXLICOFF | 2 Tabellen (TODO/DONE), Ja/Nein je Zeile, Massenaktion, Save and Refresh | Reiter „Marked as Yes or unworked“ und „Marked as No“ werden angezeigt, aber leer. Auf „Offering Details“ eine Tabelle „Add Building“ mit 0 Zeilen. Keine Schalter, keine Massenaktion. | Struktur teilweise da, Daten (Prepopulation CXLICOFFNEWSR) und Logik fehlen |
| CXSWANTRAG | Gültig ab/bis, PC-Name (CI), Software-Lookup mit Bild, Lokale Installation | Reiter „Bereits zugeordnete Lizenzen“; Tabelle „Add Building“ mit 1 Zeile ohne sichtbaren Inhalt. **Keine** der 5 Spezifikationen sichtbar. Seite bleibt im Ladezustand hängen (JS-Fehler `Cannot read properties of undefined (reading 'label')`), Reiter nicht klickbar. | schlechter als erwartet: Fehler im Rendern des Dialogs blockiert die Seite |
| CXFEA | Typ, Telefon, E-Mail, IBAN, BIC, Rechnungsnummer, Leistungsdatum, Positions-Tabelle, „Berechnen“, Gesamtbetrag, USt-ID, Begründung, Anhang Pflicht | 3 Textfelder **ohne Beschriftung**, „Rechnungsnummer“ (Pflicht), „Leistungsdatum“ (Pflicht, Datum), ein zweites Datumsfeld ohne Beschriftung, Anhang. Keine Positions-Tabelle, kein „Berechnen“, kein Gesamtbetrag, keine Begründung. | Teilweise: einfache Specs kommen, Labels fehlen teils, Tabelle und Rechenlogik fehlen |

Weitere Beobachtungen aus `log.txt` (auf allen Seiten, vermutlich harmlos): 403 auf
`graphite/MAFCONFIG/build.json` und `graphite/MAXDEMO-APP/build.json`, 404 auf
`api…/alerts/users/claudeai/types/forcelogout`, 400 auf `oslc/refreshtoken`.

## Schlussfolgerungen für die Migration
- Bestätigt: Webclient-Buttons und -Beans (CXJUMP, CXCALC, Massenaktion CXLICOFF) laufen in Self Serve nicht.
- Neu: Self Serve interpretiert Teile des Custom-Dialogs (Reiter, Tabellen). Ein fehlerhaftes Element kann die
  ganze Seite blockieren (CXSWANTRAG). Für die Migration ist zu klären, welche PRESENTATIONXML-Elemente
  Self Serve unterstützt; vermutlich ist ein Umbau auf Standard-Spezifikationen plus Self-Serve-Anpassung
  (MAF-App `selfserve`) nötig.
- Labels der CXFEA-Spezifikationen fehlen teilweise: Attribut-Beschreibungen/Spec-Labels prüfen.
- Nächster Schritt laut Plan: Zielbild je Angebot, dann Umsetzung CXJUMP, CXSWANTRAG, CXLICOFF, CXFEA.
