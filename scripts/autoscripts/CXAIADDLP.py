# CXAIADDLP: legt einen Startpunkt (Launch Point) fuer ein vorhandenes Automation Script an oder aktualisiert ihn.
# Aufruf per REST: POST /maximo/oslc/script/CXAIADDLP?script=X&lp=NAME&type=ATTRIBUTE|OBJECT&object=OBJ
#   [&attribute=ATTR][&attributeevent=2 (Aktion)][&objectevent=1 (Init)][&active=1][&dryrun=0]
from psdi.server import MXServer
from psdi.mbo import MboConstants
from com.ibm.json.java import JSONObject

def p(name, default=None):
    v = request.getQueryParam(name)
    return v if v else default

script = (p("script") or "").upper()
lp = (p("lp") or "").upper()
typ = (p("type") or "").upper()
obj = (p("object") or "").upper()
attr = (p("attribute") or "").upper()
dry = p("dryrun", "1") != "0"
res = JSONObject()
for k, v in (("script", script), ("lp", lp), ("type", typ), ("object", obj), ("attribute", attr)):
    res.put(k, v)
res.put("dryrun", dry)
ss = MXServer.getMXServer().getMboSet("AUTOSCRIPT", request.getUserInfo())
try:
    ss.setWhere("autoscript = '%s'" % script.replace("'", ""))
    ss.reset()
    s = ss.getMbo(0)
    if s is None:
        res.put("error", "Script nicht gefunden")
    else:
        lps = s.getMboSet("SCRIPTLAUNCHPOINT")
        m = None
        i = 0
        x = lps.getMbo(i)
        while x is not None:
            if x.getString("LAUNCHPOINTNAME") == lp:
                m = x
            i += 1
            x = lps.getMbo(i)
        res.put("status", "existiert" if m is not None else "neu")
        if not dry:
            if m is None:
                m = lps.add()
                m.setValue("LAUNCHPOINTTYPE", typ, MboConstants.NOACCESSCHECK)
                m.setValue("LAUNCHPOINTNAME", lp)
            m.setValue("OBJECTNAME", obj, MboConstants.NOACCESSCHECK)
            if typ == "ATTRIBUTE":
                m.setValue("ATTRIBUTENAME", attr, MboConstants.NOACCESSCHECK)
                m.setValue("ATTRIBUTEEVENT", p("attributeevent", "2"), MboConstants.NOACCESSCHECK)
            else:
                m.setValue("OBJECTEVENT", p("objectevent", "1"), MboConstants.NOACCESSCHECK)
            m.setValue("DESCRIPTION", p("description", lp))
            m.setValue("ACTIVE", p("active", "1") != "0")
            ss.save()
            res.put("status", "gespeichert")
finally:
    ss.close()
responseBody = res.serialize()
