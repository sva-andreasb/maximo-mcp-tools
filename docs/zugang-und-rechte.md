# Zugang und Rechte für den KI-Benutzer

System: https://gtmdemo.manage.inst1.apps.itz-fys45i.hub04-lb.techzone.ibm.com/maximo/
(aus dem Internet erreichbar; REST-API mit API-Key aus Claudes Cloud-Umgebung geprüft: erreichbar)

## Empfehlung für das Testsystem (einfachster Weg)

1. **MAS-Benutzer** anlegen, z. B. `CLAUDEAI`, mit Person-Datensatz, Standard-Standort und E-Mail.
2. **Berechtigungen in MAS (Suite Administration > Users)**
   - Manage-Zugriff mit Berechtigungsstufe *Premium* oder *Base* (je nach Lizenz), Rolle *Administrator* in Manage.
   - Zugriff auf die Role-Based App **Self Serve** (und ggf. *Service Requests*).
3. **Sicherheitsgruppe in Manage**: Mitglied in `MAXADMIN`. Auf einem Spielsystem spart das die Feinarbeit,
   und ich kann Fehlermeldungen nicht mit fehlenden Rechten verwechseln.
4. **API-Key** für diesen Benutzer erzeugen (Manage: *Administration > Integration > API-Schlüssel*).
5. Für die UI-Tests per Playwright zusätzlich ein **Passwort** für den Benutzer.

Key und Passwort bitte nicht in den Chat, sondern als Secret an der Cloud-Umgebung
`maximo-mcp-tools` hinterlegen (ich frage sie über einen eigenen Dialog ab).

## Minimal-Variante (falls nicht MAXADMIN)

Eigene Gruppe `CXAIDEV` mit vollem Zugriff (alle Optionen) auf:

| Bereich | Anwendung(en) | Wofür |
|---|---|---|
| Scripts | Automatisierungsscripts (AUTOSCRIPT) | Scripts lesen/anlegen/ändern, Startpunkte, MCP-Tool-Flag |
| Angebote | Angebote (PMSCOFFER), Kataloge (PMSCCAT) | Angebote prüfen und überarbeiten |
| Spezifikationen | Attribute (ASSETATTR), Klassifikationen (CLASSIFY) | ITEMSPEC/Attribute der Angebote |
| Daten | Datenbankkonfiguration (DBCONFIG), Domänen (DOMAINADM) | Tabellen CXEXPENSES/CXLICOFF_*, Relationen, Domänen CXYESNO/CXSWLOOKUP |
| Oberfläche | Anwendungsdesigner (DESIGNER), Signaturoptionen | Dialoge PMSCOFFER, Lookups (nur Analyse/Vergleich) |
| Integration | Objektstrukturen, API-Schlüssel, Migrationsmanager | REST-Zugriff, Pakete einspielen |
| Fachlich | Service Requests (SR), Softwarekatalog (TLOAMSWCTG), Self-Service-Center | Testbestellungen, Ergebnis prüfen |
| Self Serve / MAF | MAF-Konfigurationsanwendung (Self Serve anpassen) | App-Anpassungen, sofern freigeschaltet |

Zusätzlich: Gruppe mit Datenzugriff auf alle Standorte/Organisationen und
Objektstrukturen `MXAPIAUTOSCRIPT`, `MXAPIPMSCOFFERING` (o. ä.), `MXAPISR` für API-Zugriff freigeben
(bei MAXADMIN nicht nötig).

## Bootstrap-Script

`scripts/autoscripts/CXAISCRIPTADMIN.py`: wird nur gebraucht, damit auch der Maximo-eigene
MCP-Connector Scripts lesen/schreiben kann. Mit API-Key kann ich Scripts auch direkt per REST
anlegen. Einrichtung steht im Kopf der Datei.
