# CXSWLOOKUPIMG: Software aus dem Softwarekatalog (TLOAMSOFTWARE) mit Bild fuer den Self-Serve-Lookup.
# Gleicher Filter wie Table-Domain CXSWLOOKUP (nur Software mit Bild), Sortierung wie Lookup CXSWCATLOOKUP4.
# Aufruf: GET /maximo/oslc/script/CXSWLOOKUPIMG[?search=<Text>]
# Antwort: {"items":[{"_id":..,"swname":..,"description":..,"image":"data:<mime>;base64,..."}]}
from psdi.server import MXServer
from com.ibm.json.java import JSONObject, JSONArray
from java.util import Base64

search = None
try:
    search = request.getQueryParam("search")
except Exception:
    pass
where = "exists (select 1 from imglib where refobject='TLOAMSOFTWARE' and refobjectid = tloamsoftware.tloamsoftwareid)"
if search:
    s = search.replace("'", "''").upper()
    where += " and (upper(swname) like '%%%s%%' or upper(description) like '%%%s%%')" % (s, s)
res = JSONObject()
items = JSONArray()
sw = MXServer.getMXServer().getMboSet("TLOAMSOFTWARE", request.getUserInfo())
try:
    sw.setWhere(where)
    sw.setOrderBy("upper(swname)")
    sw.reset()
    m = sw.moveFirst()
    while m is not None and items.size() < 500:
        o = JSONObject()
        o.put("_id", str(m.getUniqueIDValue()))
        o.put("swname", m.getString("SWNAME"))
        o.put("description", m.getString("DESCRIPTION"))
        img = m.getMboSet("IMGLIB")
        if not img.isEmpty():
            i = img.getMbo(0)
            b = i.getBytes("IMAGE")
            if b is not None:
                o.put("image", "data:%s;base64,%s" % (i.getString("MIMETYPE") or "image/png", Base64.getEncoder().encodeToString(b)))
        items.add(o)
        m = sw.moveNext()
finally:
    sw.close()
res.put("items", items)
responseBody = res.serialize()
