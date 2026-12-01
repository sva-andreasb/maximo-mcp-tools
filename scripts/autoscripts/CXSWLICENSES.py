# CXSWLICENSES: Lizenzzuordnungen (TLOAMLICINTDIST) einer Person fuer den Self-Serve-Reiter
# "Bereits zugeordnete Lizenzen" (CXSWANTRAG). Ersetzt die Dialog-Tabelle PMSCAFFECTEDPERSON.TLOAMLICINTDIST,
# die Self Serve nicht lesen kann (Self-Serve-Tabellen zeigen nur erfasste Zeilen des Antrags).
# Aufruf: GET /maximo/oslc/script/CXSWLICENSES?personid=<PERSONID>
from psdi.server import MXServer
from com.ibm.json.java import JSONObject, JSONArray

pid = None
try:
    pid = request.getQueryParam("personid")
except Exception:
    pass
res = JSONObject()
items = JSONArray()
res.put("personid", pid)
if pid:
    ls = MXServer.getMXServer().getMboSet("TLOAMLICINTDIST", request.getUserInfo())
    try:
        ls.setWhere("personid = '%s'" % pid.replace("'", "''").upper())
        ls.setOrderBy("licensenum")
        ls.reset()
        m = ls.moveFirst()
        while m is not None and items.size() < 500:
            o = JSONObject()
            o.put("_id", str(m.getUniqueIDValue()))
            o.put("licensenum", m.getString("LICENSENUM"))
            o.put("description", m.getString("TLOAMLICENSE.DESCRIPTION"))
            items.add(o)
            m = ls.moveNext()
    finally:
        ls.close()
res.put("items", items)
responseBody = res.serialize()
