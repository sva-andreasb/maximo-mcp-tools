# CXOFFSETSCRIPT: setzt die Script-Felder eines Angebots (PMSCOFFERING).
# Aufruf per REST: POST /maximo/oslc/script/CXOFFSETSCRIPT?itemnum=CXLICOFF&field=OFFSUBMITSCRIPT&value=NAME[&dryrun=0]
# field: ADDTOCARTSCRIPT | OFFSUBMITSCRIPT | PREPOPULATIONSCRIPT. value leer = Feld leeren. dryrun ist Standard.
from psdi.server import MXServer
from psdi.mbo import MboConstants
from com.ibm.json.java import JSONObject

def p(name, default=None):
    v = request.getQueryParam(name)
    return v if v is not None else default

itemnum = (p("itemnum") or "").upper()
field = (p("field") or "").upper()
value = (p("value") or "").upper()
dry = p("dryrun", "1") != "0"
res = JSONObject()
res.put("itemnum", itemnum); res.put("field", field); res.put("value", value); res.put("dryrun", dry)
if field not in ("ADDTOCARTSCRIPT", "OFFSUBMITSCRIPT", "PREPOPULATIONSCRIPT"):
    res.put("error", "field nicht erlaubt")
else:
    ss = MXServer.getMXServer().getMboSet("PMSCOFFERING", request.getUserInfo())
    try:
        ss.setWhere("itemnum = '%s' and itemsetid = 'SET1'" % itemnum.replace("'", ""))
        ss.reset()
        m = ss.getMbo(0)
        if m is None:
            res.put("error", "Angebot nicht gefunden")
        else:
            res.put("old", m.getString(field))
            if not dry:
                m.setValue(field, value, MboConstants.NOACCESSCHECK)
                ss.save()
                res.put("saved", True)
    finally:
        ss.close()
responseBody = res.serialize(True)
