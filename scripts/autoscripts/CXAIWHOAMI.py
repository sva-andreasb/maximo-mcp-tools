# CXAIWHOAMI 1.2.0 - Diagnose, nur lesend.
# Gibt aus, welche Benutzer- und Standortwerte das UserInfo-Objekt der aktuellen Anfrage hat,
# welche Java-Klasse hinter dem Objekt CDUICR steckt und welche Standort-Methoden sie hat.
# Hintergrund: Self Serve meldet CTGRC2508E (kein Standard-Standort), obwohl MAXUSER.DEFSITE gesetzt ist.
# Aufruf: /maximo/api/script/CXAIWHOAMI (API-Key) oder /maximo/oslc/script/CXAIWHOAMI (Browser-Session).
# Es werden keine Daten geaendert (kein add(), kein save()).
from psdi.server import MXServer
from java.util import HashMap

responseHeaders.put("content-type", "application/json")
ui = request.getUserInfo()
out = HashMap()
for name in ("getUserName", "getLoginUserName", "getPersonId", "getInsertSite", "getInsertOrg"):
    try:
        out.put(name, unicode(getattr(ui, name)()))
    except Exception, e:
        out.put(name, "n/a: " + e.__class__.__name__)

try:
    ms = [m.getName() for m in ui.getClass().getMethods() if "site" in m.getName().lower()]
    out.put("UserInfo.siteMethods", ",".join(sorted(set(ms))))
except Exception, e:
    out.put("UserInfo.siteMethods", "n/a: " + e.__class__.__name__)

try:
    info = MXServer.getMXServer().getMaximoDD().getMboSetInfo("CDUICR")
    out.put("CDUICR.mboClass", unicode(info.getClassName()))
    mc = MXServer.getMXServer().getMboSet("CDUICR", ui).getClass()
    out.put("CDUICR.setClass", unicode(mc))
except Exception, e:
    out.put("CDUICR.mboClass", "n/a: " + e.__class__.__name__ + " " + unicode(e)[:120])

try:
    from java.lang import Class
    mboName = unicode(MXServer.getMXServer().getMaximoDD().getMboSetInfo("CDUICR").getClassName())
    sc = Class.forName(mboName.replace("Set", "")) if mboName.endswith("Set") else None
    if sc is not None:
        ms = [m.getName() + "(" + ",".join([c.getSimpleName() for c in m.getParameterTypes()]) + ")" for m in sc.getDeclaredMethods()]
        out.put("CDUICR.mboMethods", ",".join(sorted(set(ms))))
        fs = [f.getName() for f in sc.getDeclaredFields()]
        out.put("CDUICR.mboFields", ",".join(sorted(fs)))
except Exception, e:
    out.put("CDUICR.mboMethods", "n/a: " + e.__class__.__name__ + " " + unicode(e)[:160])

try:
    us = MXServer.getMXServer().getMboSet("MAXUSER", ui)
    us.setWhere("userid = 'BOB'")
    us.reset()
    u = us.getMbo(0)
    if u is not None:
        out.put("MAXUSER.DEFSITE", unicode(u.getString("DEFSITE")))
        out.put("MAXUSER.QUERYWITHSITE", unicode(u.getString("QUERYWITHSITE")))
    us.close()
except Exception, e:
    out.put("MAXUSER.DEFSITE", "n/a: " + e.__class__.__name__ + " " + unicode(e)[:160])

responseBody = '{' + ','.join(['"%s":"%s"' % (k, unicode(out.get(k)).replace('"', "'")) for k in sorted(out.keySet())]) + '}'
