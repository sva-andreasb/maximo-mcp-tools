# CXAIADDSIGOPT: legt eine Signaturoption an (ohne Rechte zu vergeben).
# Aufruf per REST: POST /maximo/oslc/script/CXAIADDSIGOPT?app=PMSCOFFER&optionname=X&description=Y&dryrun=0
from psdi.server import MXServer
from com.ibm.json.java import JSONObject

def p(name, default=None):
    v = request.getQueryParam(name)
    return v if v else default

app = (p("app") or "").upper()
opt = (p("optionname") or "").upper()
desc = p("description", opt)
dry = p("dryrun", "1") != "0"
res = JSONObject()
res.put("app", app)
res.put("optionname", opt)
res.put("dryrun", dry)
if not app or not opt:
    res.put("error", "app und optionname angeben")
else:
    ss = MXServer.getMXServer().getMboSet("SIGOPTION", request.getUserInfo())
    try:
        ss.setWhere("app = '%s' and optionname = '%s'" % (app.replace("'", ""), opt.replace("'", "")))
        ss.reset()
        if not ss.isEmpty():
            res.put("status", "existiert bereits")
        elif dry:
            res.put("status", "wuerde angelegt")
        else:
            m = ss.add()
            m.setValue("APP", app)
            m.setValue("OPTIONNAME", opt)
            m.setValue("DESCRIPTION", desc)
            m.setValue("ESIGENABLED", False)
            m.setValue("VISIBLE", True)
            ss.save()
            res.put("status", "angelegt")
    finally:
        ss.close()
responseBody = res.serialize()
