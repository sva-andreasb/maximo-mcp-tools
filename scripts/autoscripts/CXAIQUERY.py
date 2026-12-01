# CXAIQUERY: liest Datensaetze eines beliebigen Maximo-Objekts (nur lesend, als aufrufender Benutzer).
# Aufruf per REST: POST /maximo/oslc/script/CXAIQUERY?object=SIGOPTION&where=...&attrs=A,B,C&max=50
from psdi.server import MXServer
from com.ibm.json.java import JSONObject, JSONArray

def p(name, default=None):
    v = request.getQueryParam(name)
    return v if v else default

obj = (p("object") or "").upper()
where = p("where", "1=1")
attrs = [a.strip().upper() for a in (p("attrs") or "").split(",") if a.strip()]
mx = int(p("max", "50"))
res = JSONObject()
res.put("object", obj)
res.put("where", where)
rows = JSONArray()
ss = MXServer.getMXServer().getMboSet(obj, request.getUserInfo())
try:
    ss.setWhere(where)
    ss.reset()
    if not attrs:
        attrs = [a.getName() for a in ss.getMboSetInfo().getAttributes() if a.isPersistent()][:40]
    i = 0
    m = ss.moveFirst()
    while m is not None and i < mx:
        r = JSONObject()
        for a in attrs:
            try:
                r.put(a, m.getString(a))
            except Exception, e:
                r.put(a, "!" + str(e))
        rows.add(r)
        i += 1
        m = ss.moveNext()
    res.put("count", ss.count())
finally:
    ss.close()
res.put("rows", rows)
responseBody = res.serialize()
