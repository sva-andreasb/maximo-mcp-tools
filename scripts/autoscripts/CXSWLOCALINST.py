# CXSWLOCALINST: CXSWANTRAG - Feld "Lokale Installation auf folgendem System" (CX_SWANTRAG_ASSET) nur sichtbar und
# Pflicht, wenn "Lokale Installation" (CX_SWANTRAG_LOCAL) = Yes. Arbeitet auf den Spezifikationen des Antrags (TICKETSPEC).
# Startpunkt: CXSWLOCALINST_ATTR (Attribut TICKETSPEC.ALNVALUE, Aktion).
# Wirkung: bei "No" wird ein bereits erfasster Systemname geleert; Flags HIDDEN/REQUIRED fuer den Webclient.
# Self Serve: Ein-/Ausblenden und Pflicht steuert die App-Anpassung (apps/SELFSERVE, CX_RULES), weil CDUICRUPDATE
# die Flags des Clients (spi:ishidden/spi:isrequired) uebernimmt und Server-Flags damit ueberschreibt.
# Startpunkt CXSWLOCALINST_INIT (Objekt TICKETSPEC, Init) ist INAKTIV: er liess das Anlegen des Entwurfs scheitern
# (CDUIDRAFTCR: STEP ADD-SR-TO-CART). Nicht wieder aktivieren.
from psdi.mbo import MboConstants

LOCAL = "CX_SWANTRAG_LOCAL"
TARGET = "CX_SWANTRAG_ASSET"

def find(ms, a):
    i = 0
    m = ms.getMbo(i)
    while m is not None:
        if m.getString("ASSETATTRID") == a:
            return m
        i += 1
        m = ms.getMbo(i)
    return None

def apply(t, yes):
    t.setFieldFlag("ALNVALUE", MboConstants.HIDDEN, not yes)
    t.setFieldFlag("ALNVALUE", MboConstants.REQUIRED, yes)
    if not yes and not t.isNull("ALNVALUE") and launchPoint == "CXSWLOCALINST_ATTR":
        t.setValueNull("ALNVALUE", MboConstants.NOACCESSCHECK | MboConstants.NOVALIDATION)

a = mbo.getString("ASSETATTRID")
if a == LOCAL and launchPoint == "CXSWLOCALINST_ATTR":
    t = find(mbo.getThisMboSet(), TARGET)
    if t is not None:
        apply(t, mbo.getString("ALNVALUE") == "Yes")
