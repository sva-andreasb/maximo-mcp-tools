# CXJUMP

Zielbild: siehe [docs/zielbilder.md](../../docs/zielbilder.md#cxjump).

## Migrationsstand (2026-11-30)
- Neuer Dialog **CXJumpSS** in PMSCOFFER (`apps/PMSCOFFER/dialog-CXJumpSS.xml`), Kopie von CXOnlyLinkButton:
  `helpgrid` durch `statictext` ersetzt, Webclient-Button CXJUMPTOAPP durch `statictext` mit HTML-Link
  `/maximo/ui/?event=loadapp&value=ASSET` (target `_top`). Original-Dialog CXOnlyLinkButton unverändert.
- Angebot CXJUMP zeigt auf CXJumpSS (`PMSCOFFERING.PRESENTATIONXML = CXJumpSS`, per REST CDUIOFF PATCH).
  Rücksetzen: PRESENTATIONXML wieder auf `CXOnlyLinkButton`.
- Self Serve: Hinweistext und Link werden angezeigt, Klick öffnet Assets in der Manage-Shell
  (Screenshots `snapshots/selfserve/2026-11-30/cxjump-v1/`). Inline-Styles am Link entfernt Self Serve.
- Sicherung PMSCOFFER vor dem Import: `apps/PMSCOFFER/PMSCOFFER-2026-11-30-export.xml`.

- **Ziel-App aus Assetattribute `CX_JUMP_APP`** (ALN, neu angelegt). Am Angebot als Spezifikation mit Wert `ASSET`
  (PMSCITEMDIALOG, per REST). Im Dialog: `statictext` mit `{0}` und `paramvalue dataattribute="ALNVALUE1"`.
  Gegenprobe: Wert WOTRACK öffnete Work Order Tracking, danach wieder ASSET.

## Offen
- Das Feld „Zielanwendung (Self Serve Sprung)“ wird in Self Serve schreibgeschützt angezeigt. `hidden` lässt sich
  per REST nicht setzen; im Angebot unter Spezifikationen „Ausgeblendet“ setzen (UI) oder anderen Weg finden.
- `allowaddtocart=false` blendet Submit in Self Serve nicht aus (getestet, wieder auf true).
- Submit/Cancel sind weiterhin sichtbar; ein Absenden würde einen SR erzeugen.
- Im Webclient zeigt CXJumpSS jetzt Link statt Button (Webclient-Nutzer könnten auf CXOnlyLinkButton bleiben).
