# Architektur-Vorschlag: KI-Zugriff auf Maximo 9.2 (Testsystem)

Stand: 2026-11-30, Entwurf zur Abstimmung mit Andreas.

## 1. Ausgangslage (geprüft)

- Das Testsystem stellt bereits einen **MCP-Server** bereit (Connector `Maximo_9_2_MCP`),
  den Claude erreicht. Er veröffentlicht zwei Arten von Tools:
  - `os_*`: Object-Structure-Aktionen (z. B. `os_mxapiasset-entermeterreading`).
  - `script_*`: Automation Scripts, bei denen in AUTOSCRIPT das Feld **`aitool` ("MCP Tool")**
    gesetzt ist. Vorhanden: `script_cxssofferanalyze` (lesend), `script_cxssofferfix`
    (Dry-Run/Fix), `script_cxlicoffapi` (REST-Fassade für CXLICOFF).
  - `apischema`: liefert das JSON-Schema einer Object Structure (z. B. MXAPIAUTOSCRIPT).
- Folge: **Jedes neue Automation Script mit `aitool=true` wird automatisch zu einem MCP-Tool.**
  Das ist der Hebel für alles Weitere.
- Lücke: Es gibt noch **kein Tool zum Lesen/Schreiben von Automation Scripts**, von
  Angebotsdaten im Rohformat (PMSCOFFERING, PRESENTATIONXML, ITEMSPEC, Launch Points)
  oder von Self-Serve-/MAF-Konfiguration. Ohne dieses "Henne-Ei"-Bootstrap kann Claude
  keine Scripts anlegen.

## 2. Zielarchitektur (3 Schichten)

```
Claude (Projekt-Threads)
  |
  |-- (A) Maximo-eigener MCP-Server  ---> script_* / os_* Tools im Testsystem
  |
  |-- (B) eigener MCP-Server "maximo-dev" (dieses Repo, Python oder Node)
  |        REST/OSLC mit API-Key  ---> /maximo/api/os/..., /maximo/api/script/...
  |        Git-Sync               ---> scripts/autoscripts/*.py <-> AUTOSCRIPT.source
  |
  '-- (C) Browser-Automatisierung (Playwright) ---> Self Serve UI, MAS Admin, Classic UI
```

### (A) Tools als Automation Scripts im System (sofort nutzbar, kein Netzwerkzugang nötig)

Ein kleines Bootstrap-Script, das Andreas **einmal manuell** anlegt, schaltet den Rest frei:

| Tool (Script) | Zweck | Modus |
|---|---|---|
| `CXAIScriptAdmin` | Scripts auflisten, Quelltext lesen, anlegen/ändern (inkl. Variablen, Launch Points), aktivieren; vor jedem Schreiben Backup in eine Historie | read / write mit `dryrun` |
| `CXAIOfferDump` | Ein Angebot komplett exportieren: PMSCOFFERING, PRESENTATIONXML, ITEMSPEC/Attribute, Kataloge, Status, zugehörige Scripts/Launch Points | read |
| `CXAIOfferEdit` | Gezielte Änderungen an Angebot/ITEMSPEC/Präsentation | write mit `dryrun` |
| `CXAIQuery` | Generische, auf Whitelist beschränkte MBO-Abfrage (z. B. MAXOBJECT, MAXATTRIBUTE, DOMAIN, SR/TICKETSPEC) für Diagnose | read |
| `CXAILog` | Letzte Zeilen des Script-Logs bzw. eigenes Log-Objekt lesen | read |
| vorhanden: `cxssofferanalyze`, `cxssofferfix` | Migrationsbefunde und Fixes | - |

Konvention: Präfix `CXAI*`, jedes schreibende Tool hat `dryrun=1` als Default,
Quelltext aller Scripts liegt in `scripts/autoscripts/` und wird nach jeder Änderung committed.

### (B) Eigener MCP-Server im Repo (wenn Netzwerkzugang möglich)

Nur sinnvoll, wenn die Cloud-Umgebung von Claude oder Andreas' Rechner das Testsystem
per HTTPS erreicht. Vorteile: Git als "Source of Truth" für Scripts (Deploy aus dem Repo),
Massen-Export, Diffs, Rollback, unabhängig von Script-Limits im System.
Technik: Python `mcp` SDK, `requests`, Auth per MAS-API-Key (`apikey`-Header),
Endpunkte `/maximo/api/os/mxapiautoscript`, `/maximo/api/os/<offering-os>`,
`/maximo/api/script/<name>`.

### (C) Self Serve (MAF) anpassen und testen

- **Funktionstest der Angebote**: Playwright steuert Self Serve (Katalog öffnen, Angebot
  bestellen, Felder füllen, absenden) und vergleicht mit dem Ablauf aus den Videos.
  Läuft entweder in Claudes Cloud-Container (falls das System öffentlich erreichbar ist)
  oder über den eingebauten Browser auf Andreas' Rechner.
- **App-Konfiguration**: Self Serve ist eine MAF-App. Anpassungen laufen in 9.2 über die
  Anwendung zur MAF-Konfiguration (app.xml/Customizations) bzw. die MAF-Entwicklungswerkzeuge.
  Welcher Weg in diesem System freigeschaltet ist, muss noch geprüft werden.
- Wo Self Serve die Webclient-Beans/Events des Self-Service-Centers nicht kennt
  (siehe Analyse), ist der Ersatz voraussichtlich:
  - Standard-Präsentation + ITEMSPEC-Attribute statt eigener Dialoge (`PRESENTATION_DEFAULT`),
  - Logik aus Custom-Events (`CXCALC`, `CXLICOFF*`, `CXJUMPTOAPP`, `CXLAUNCH_ANFNEU`) in
    Attribut-/Objekt-Launch-Points oder REST-Fassaden (wie `cxlicoffapi`) verschieben,
  - nur wenn das nicht reicht: eigene MAF-Erweiterung in Self Serve, die die Fassade aufruft.

## 3. Vorgehen pro Angebot

1. Material von Andreas einsortieren (`offers/<ITEMNUM>/`).
2. `CXAIOfferDump` + `cxssofferanalyze` -> Befunde festhalten.
3. Zielbild festlegen (was bleibt Standard, was wird Script, was wird MAF-Erweiterung).
4. Umsetzen mit `dryrun`, dann scharf; Scripts ins Repo.
5. Playwright-Test gegen den Ablauf aus Video/Beschreibung, Ergebnis dokumentieren.

Reihenfolge-Vorschlag nach Aufwand: CXJUMP (ein Link-Event) -> CXSWANTRAG -> CXLICOFF
(hat schon eine REST-Fassade) -> CXFEA (Tabelle mit Complex-Item-Bean, Berechnung).

## 4. Offene Punkte / benötigte Angaben

Siehe Abschnitt "Fragen an Andreas" in der Thread-Nachricht; Antworten werden hier nachgetragen.
