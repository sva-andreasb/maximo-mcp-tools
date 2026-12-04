#CXFEAAPI
#
# REST-Fassade fuer das Angebot CXFEA (Erstattung und Auslagen) in Self Serve / MAF.
# Ersetzt die Positionstabelle (CXEXPENSES) und den Button "Berechnen" (CXCALC) des Webclient-Dialogs.
#
# Aufruf:  POST /maximo/oslc/script/CXFEAAPI   (JSON-Body)
#   action=load    ticketid                          -> Positionen und Summe der Entwurfs-SR
#   action=add     ticketid                          -> leere Position anhaengen
#   action=set     ticketid, id, field, value        -> Feld einer Position aendern (field = description | amount | price)
#   action=delete  ticketid, id                      -> Position loeschen
#
# Nach jeder Aenderung wird die Summe neu berechnet und in die Angebotsfelder der SR geschrieben
# (PMSCCRSPEC: ALNVALUE2 = CXFEA_GESAMTBRUTTO im Benutzerformat, ALNVALUE3 = CXFEA_GERMANBRUTTO deutsch),
# wie bisher CXOFFFEA_CALCULATE. Antwort: state = {ticketid, rows[], total, totalGerman}.
#
# Keine Abhaengigkeit zu LIB_GENERAL, kein Python-json (Jython).

from psdi.server import MXServer
from psdi.mbo import SqlFormat
from com.ibm.json.java import JSONObject, JSONArray
from java.lang import Throwable
from java.text import NumberFormat
from java.util import Locale

CFG = {
    "checkOwner": True,   # nur eigene SR (AFFECTEDPERSON/REPORTEDBY) bearbeiten
}

mxServer = MXServer.getMXServer()


# ---------------------------------------------------------------- Parameter

_body = None

def _parseBody():
    global _body
    if _body is None:
        _body = JSONObject()
        try:
            if requestBody:
                parsed = JSONObject.parse(requestBody)
                if parsed is not None:
                    _body = parsed
        except (Throwable, Exception):
            pass
    return _body

def param(name, default=None):
    body = _parseBody()
    if body.containsKey(name) and body.get(name) is not None:
        return body.get(name)
    try:
        v = request.getQueryParam(name)
        if v is not None and unicode(v) != u"":
            return v
    except (Throwable, Exception):
        pass
    return default

def toNumber(v, default=0.0):
    s = unicode(v if v is not None else u"").strip().replace(u" ", u"")
    if not s:
        return default
    if u"," in s and u"." in s:
        # letztes Trennzeichen ist das Dezimalzeichen
        if s.rfind(u",") > s.rfind(u"."):
            s = s.replace(u".", u"").replace(u",", u".")
        else:
            s = s.replace(u",", u"")
    elif u"," in s:
        s = s.replace(u",", u".")
    try:
        return float(s)
    except ValueError:
        raise Exception(u"'{}' ist keine Zahl".format(v))


# ---------------------------------------------------------------- SR-Zugriff

def getSrSet(ticketid):
    srSet = mxServer.getMboSet("SR", userInfo)
    sf = SqlFormat(userInfo, "ticketid = :1")
    sf.setObject(1, "SR", "TICKETID", unicode(ticketid))
    srSet.setWhere(sf.format())
    srSet.reset()
    if srSet.isEmpty():
        srSet.cleanup()
        raise Exception(u"Service Request {} nicht gefunden".format(ticketid))
    sr = srSet.moveFirst()
    if CFG["checkOwner"]:
        me = userInfo.getPersonId()
        if me not in (sr.getString("AFFECTEDPERSON"), sr.getString("REPORTEDBY")):
            srSet.cleanup()
            raise Exception(u"Service Request {} gehoert nicht zum angemeldeten Benutzer".format(ticketid))
    return srSet


# ---------------------------------------------------------------- Fachlogik

def fmt(locale, value):
    f = NumberFormat.getNumberInstance(locale)
    f.setMinimumFractionDigits(2)
    f.setMaximumFractionDigits(2)
    return f.format(value)

def computeTotal(sr):
    expSet = sr.getMboSet("CXEXPENSES")   # kein reset(): ungespeicherte Aenderungen muessen erhalten bleiben
    total = 0.0
    m = expSet.moveFirst()
    while m:
        if not m.toBeDeleted():
            total = total + (m.getInt("AMOUNT") * m.getDouble("PRICE"))
        m = expSet.moveNext()
    return total

def writeTotal(sr, total):
    # wie CXOFFFEA_CALCULATE: Benutzerformat in CXFEA_GESAMTBRUTTO (ALNVALUE2), deutsch in CXFEA_GERMANBRUTTO (ALNVALUE3)
    specSet = sr.getMboSet("PMSCCRSPEC")
    spec = specSet.moveFirst()
    if spec is None:
        return
    spec.setValue("ALNVALUE2", fmt(userInfo.getLocale(), total), spec.NOACTION)
    spec.setValue("ALNVALUE3", fmt(Locale.GERMAN, total), spec.NOACTION)

def findRow(sr, rowId):
    expSet = sr.getMboSet("CXEXPENSES")
    m = expSet.moveFirst()
    while m:
        if m.getInt("CXEXPENSESID") == rowId:
            return m
        m = expSet.moveNext()
    raise Exception(u"Position {} nicht gefunden".format(rowId))

def addRow(sr):
    expSet = sr.getMboSet("CXEXPENSES")
    m = expSet.addAtEnd()
    m.setValue("AMOUNT", 1)
    m.setValue("PRICE", 0.0)

def setField(sr, rowId, field, value):
    field = unicode(field or u"").strip().lower()
    m = findRow(sr, rowId)
    if field == u"description":
        m.setValue("DESCRIPTION", unicode(value if value is not None else u""))
    elif field == u"amount":
        n = int(toNumber(value, 0.0))
        if n < 0:
            raise Exception(u"Die Anzahl darf nicht negativ sein")
        m.setValue("AMOUNT", n)
    elif field == u"price":
        m.setValue("PRICE", toNumber(value, 0.0))
    else:
        raise Exception(u"Unbekanntes Feld '{}' (erlaubt: description, amount, price)".format(field))

def deleteRow(sr, rowId):
    findRow(sr, rowId).delete()

def stateJson(srSet):
    sr = srSet.moveFirst()
    expSet = sr.getMboSet("CXEXPENSES")
    expSet.reset()
    rows = JSONArray()
    total = 0.0
    m = expSet.moveFirst()
    while m:
        row = JSONObject()
        row.put("id", m.getInt("CXEXPENSESID"))
        row.put("description", m.getString("DESCRIPTION"))
        row.put("amount", m.getInt("AMOUNT"))
        row.put("price", m.getDouble("PRICE"))
        sub = m.getInt("AMOUNT") * m.getDouble("PRICE")
        row.put("sum", fmt(userInfo.getLocale(), sub))
        rows.add(row)
        total = total + sub
        m = expSet.moveNext()
    state = JSONObject()
    state.put("ticketid", sr.getString("TICKETID"))
    state.put("rows", rows)
    state.put("total", fmt(userInfo.getLocale(), total))
    state.put("totalGerman", fmt(Locale.GERMAN, total))
    return state


# ---------------------------------------------------------------- Dispatcher

result = JSONObject()
srSet = None
try:
    action = unicode(param("action", u"load")).strip().lower()
    result.put("action", action)
    ticketid = param("ticketid")
    if not ticketid:
        raise Exception(u"Parameter 'ticketid' fehlt")
    srSet = getSrSet(ticketid)
    sr = srSet.moveFirst()

    if action == u"load":
        pass
    elif action == u"add":
        addRow(sr)
    elif action == u"set":
        setField(sr, int(toNumber(param("id"))), param("field"), param("value"))
    elif action == u"delete":
        deleteRow(sr, int(toNumber(param("id"))))
    else:
        raise Exception(u"Unbekannte action '{}'".format(action))

    if action != u"load":
        writeTotal(sr, computeTotal(sr))
        srSet.save()
        srSet.reset()

    result.put("state", stateJson(srSet))
    result.put("ok", True)
except (Throwable, Exception) as e:
    result.put("ok", False)
    result.put("error", unicode(e))
    service.log(u"CXFEAAPI Fehler: {}".format(unicode(e)))
finally:
    if srSet is not None:
        srSet.cleanup()

responseBody = result.serialize(True)
