# CXLICDEMODATA: legt Demo-Eintraege in CXLICDATA fuer eine Person an (Testdaten fuer CXLICOFF).
# Aufruf per REST: POST /maximo/oslc/script/CXLICDEMODATA?personid=CLAUDEAI&count=12&dryrun=0
# dryrun ist Standard (1). Legt nur an, wenn die Person noch keine Eintraege hat.
from psdi.server import MXServer
from com.ibm.json.java import JSONObject

def p(name, default=None):
    v = request.getQueryParam(name)
    return v if v else default

person = (p("personid") or "").upper()
count = int(p("count", "12"))
dry = p("dryrun", "1") != "0"
res = JSONObject()
res.put("personid", person)
res.put("dryrun", dry)
ss = MXServer.getMXServer().getMboSet("CXLICDATA", request.getUserInfo())
try:
    if not person:
        res.put("error", "personid fehlt")
    else:
        ss.setWhere("personid = '%s'" % person.replace("'", "''"))
        ss.reset()
        existing = ss.count()
        res.put("existing", existing)
        if existing == 0 and not dry:
            for i in range(1, count + 1):
                m = ss.add()
                m.setValue("PERSONID", person)
                m.setValue("DESCRIPTION", u"Lizenz %02d - Demo %s" % (i, person))
                m.setValue("YES", False)
                m.setValue("NO", False)
            ss.save()
            res.put("created", count)
        else:
            res.put("created", 0)
finally:
    ss.close()
responseBody = res.serialize(True)
