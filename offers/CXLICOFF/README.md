# CXLICOFF – Jährliche Lizenzprüfung (LicOff Demo)

Zielbild: [docs/zielbilder.md](../../docs/zielbilder.md#cxlicoff--jährliche-lizenzprüfung). Original-Material: `original/`.

## Stand 2026-12-03: läuft in Self Serve

Abgenommen per `tests/selfserve/cxlicoff-flow.js --submit` (SR 1299, Status APPR, Langbeschreibung und CXLICDATA aktualisiert).

| Teil | Umsetzung |
|---|---|
| Befüllen beim Öffnen | Prepopulation `CXLICOFFNEWSR` (unverändert bis auf das entfernte `save()`, siehe unten) |
| Reiter „Marked as Yes or unworked“ / „Marked as No“ | Self-Serve-Anpassung (Anpassung 6 in `apps/SELFSERVE/README.md`): Tabelle mit Suche, 20 Zeilen je Seite, Auswahlkästchen, Ja/Nein-Button je Zeile |
| Mark as Yes / Mark as No / Save and refresh | Buttons über der Tabelle, rufen `CXLICOFFAPI` (`mark`, `set`, `save`) mit der Ticket-ID des Entwurfs auf |
| Ja/Nein schließen sich aus | Attribut-Launch-Points CLYYES, CLYNO, CLNYES, CLNNO auf `CXLICOFFBUTTONCHECK` (2026-12-03 angelegt) |
| Auswertung beim Absenden | `PMSCOFFERING.OFFSUBMITSCRIPT = CXLICOFFSRCHANGES` (2026-12-03 gesetzt) |

| Nur die beiden Reiter (kein „Offering Details“, keine Tabelle „Add Building“, keine Anhänge) | Self-Serve-Anpassung 8 (`CX_OFFER_UI`, 2026-12-07) |

## Erkenntnisse

- **Self Serve ruft das ADDTOCARTSCRIPT nicht auf.** Es läuft dort nur das `OFFSUBMITSCRIPT` des Angebots, beim Absenden,
  mit denselben Variablen (`offeringAttributes` = PMSCCRSPECV, dazu `offering`, `cart`). Nachgewiesen mit `CXPROBEOFFSUBMIT`.
  ADDTOCARTSCRIPT bleibt für den Webclient stehen. Gilt genauso für CXFEA (`CXOFFFEA_SUBMIT`).
- **Kein `save()` in Prepopulation-Scripts.** `yesSet.save()` in CXLICOFFNEWSR speicherte die Entwurfs-SR, bevor Self Serve
  sie dem Warenkorb zuordnete (`SR.PMSCCRID` leer). Das Absenden scheiterte dann mit
  `Cannot invoke "PmScCRRemote.getRelatedSRs()" because "cr" is null`.
- Self Serve zeigt die Tabellen und Buttons des Custom-Dialogs nicht an, nur die Reiter. Deshalb die App-Anpassung.

## Hilfs-Scripts

- `CXLICDEMODATA` – legt Demo-Einträge in CXLICDATA für eine Person an (claudeai: 12 Einträge „Lizenz 01..12“).
- `CXOFFSETSCRIPT` – setzt ADDTOCARTSCRIPT / OFFSUBMITSCRIPT / PREPOPULATIONSCRIPT eines Angebots (Dry-Run Standard).
- `CXPROBEOFFSUBMIT` – Diagnose, schreibt die Variablen eines Script-Aufrufs als CXLICDATA-Zeile mit PERSONID `CXPROBE`.

## Offen

- Delegation (dritte Tabelle CXLICOFF_DELE) ist nicht im Demo.
- Die Testdaten von claudeai sind nach dem Abnahmetest teils bewertet (Lizenz 12 Ja, 10 und 11 Nein). Der Test erwartet
  Lizenz 10 bis 12 im Ja-Reiter; vor einem erneuten Lauf in CXLICDATA zurücksetzen.
