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

## Offen
- Ziel-App aus Assetattribute `CX_JUMP_APP` statt fest ASSET.
- Submit/Cancel sind weiterhin sichtbar; ein Absenden würde einen SR erzeugen.
- Im Webclient zeigt CXJumpSS jetzt Link statt Button (Webclient-Nutzer könnten auf CXOnlyLinkButton bleiben).
