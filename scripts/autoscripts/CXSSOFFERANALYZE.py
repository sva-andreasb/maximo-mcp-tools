# =============================================================================
# CXSSOFFERANALYZE - MCP-Tool (nur lesend)
# Analysiert Service-Catalog-Angebote darauf, warum sie in der Self-Serve-App
# von Maximo IT 9.2 nicht funktionieren. Logik liegt in CXSSOFFERLIB.
#
# Variablen (Typ IN, Bindung LITERAL, Standardwert leer) -> Eingabeschema:
#   offering    Angebotsnummer (ITEMNUM). Leer = alle Angebote mit Status 'status'
#   itemsetid   Optional, Item Set
#   mode        analyze (Standard) | inspect (Datenmodell + Rohwerte anzeigen)
#   status      Statusfilter fuer Massenanalyse, Standard ACTIVE, 'ALL' = alle
#   maxresults  Max. Anzahl analysierter Angebote, Standard 50
#   scripts     1 (Standard) = Automatisierungsskripte mitpruefen, 0 = nicht
# Antwort: JSON in responseBody. Variable responseBody (Typ OUT) anlegen!
# =============================================================================
import sys
from java.lang import Throwable, String as JString
from com.ibm.json.java import JSONObject, JSONArray
from psdi.util.logging import MXLoggerFactory
from java.util import HashMap

PARAMS = ["offering", "itemsetid", "mode", "status", "maxresults", "scripts"]

# -----------------------------------------------------------------------------
# JSON ohne Python-Standardbibliothek (Maximo-Jython hat kein json-Modul)
# -----------------------------------------------------------------------------
def _jsonEsc(s):
    out = []
    for ch in s:
        o = ord(ch)
        if ch == u'"':
            out.append(u'\\"')
        elif ch == u'\\':
            out.append(u'\\\\')
        elif ch == u'\n':
            out.append(u'\\n')
        elif ch == u'\r':
            out.append(u'\\r')
        elif ch == u'\t':
            out.append(u'\\t')
        elif o < 0x20:
            out.append(u'\\u%04x' % o)
        else:
            out.append(ch)
    return u''.join(out)


def toJson(v):
    if v is None:
        return u'null'
    if v is True:
        return u'true'
    if v is False:
        return u'false'
    if isinstance(v, (int, long, float)):
        return unicode(v)
    if isinstance(v, dict):
        return u'{' + u','.join([u'"%s":%s' % (_jsonEsc(unicode(k)), toJson(x)) for (k, x) in v.items()]) + u'}'
    if isinstance(v, (list, tuple, set, frozenset)):
        return u'[' + u','.join([toJson(x) for x in v]) + u']'
    return u'"' + _jsonEsc(unicode(v)) + u'"'


def _fromJava(o):
    if isinstance(o, JSONObject):
        return dict([(unicode(k), _fromJava(o.get(k))) for k in o.keySet()])
    if isinstance(o, JSONArray):
        return [_fromJava(x) for x in o]
    if isinstance(o, JString):
        return unicode(o)
    return o


def fromJson(s):
    if not s:
        return {}
    return _fromJava(JSONObject.parse(unicode(s)))


def handleException(err, throwException=False, additionalInfo=None, printStackTrace=True):
    # Eigenstaendig: schreibt in die Log-Kategorie maximo.script.CXSSOFFERLIB
    try:
        log = MXLoggerFactory.getLogger("maximo.script.CXSSOFFERLIB")
        text = "%s: %s" % (additionalInfo or "CXSSOFFER", unicode(err))
        if isinstance(err, Throwable):
            log.error(text, err)
        else:
            tb = sys.exc_info()[2]
            if printStackTrace and tb is not None:
                while tb.tb_next is not None:
                    tb = tb.tb_next
                text += " (Zeile %s)" % tb.tb_lineno
            log.error(text)
    except (Throwable, Exception):
        pass
    if throwException:
        raise err


def _body():
    try:
        b = globals().get("requestBody")
        if b:
            d = fromJson(b)
            if isinstance(d, dict):
                return dict([(k.lower(), v) for (k, v) in d.items()])
    except (Throwable, Exception):
        pass
    return {}


def _param(name, body):
    # 1) Script-Variable (MCP-Eingabe), 2) Query-Parameter, 3) JSON-Body
    v = globals().get(name)
    if v in (None, ""):
        try:
            r = globals().get("request")
            if r is not None:
                v = r.getQueryParam(name)
        except (Throwable, Exception):
            v = None
    if v in (None, ""):
        v = body.get(name)
    return None if v in (None, "") else v


params = {}
try:
    body = _body()
    for n in PARAMS:
        v = _param(n, body)
        if v is not None:
            params[n] = v
    log = MXLoggerFactory.getLogger("maximo.script.CXSSOFFERLIB")
    log.info("CXSSOFFERANALYZE: Eingaben %s" % toJson(params))
    ctx = HashMap()
    ctx.put("cxFunction", "analyze")
    ctx.put("cxParams", toJson(params))
    ctx.put("cxUserInfo", userInfo)
    ctx.put("cxService", service)
    service.invokeScript("CXSSOFFERLIB", ctx)
    res = ctx.get("cxResult")
    if not res:
        res = toJson({"ok": False, "error": "CXSSOFFERLIB hat kein Ergebnis geliefert (cxResult leer). Log maximo.script.CXSSOFFERLIB pruefen."})
    log.info("CXSSOFFERANALYZE: Ergebnis mit %s Zeichen" % len(unicode(res)))
    # "received" zeigt, welche Eingaben tatsaechlich angekommen sind
    responseBody = JString(u'{"received":' + toJson(params) + u',"result":' + unicode(res) + u'}')
except (Throwable, Exception) as e:
    handleException(e, False, "CXSSOFFERANALYZE")
    responseBody = JString(toJson({"received": params, "result": {"ok": False, "error": unicode(e)}}))
