#CXLICOFFAPI
#
# REST-Fassade fuer das Lizenz-Angebot CXLICOFF (Self Serve / MAF).
# Ersetzt die Webclient-Teile von CXLICOFFNEWSR, CXLICSRUPDATESEL,
# CXLICSRSAVE und CXLICOFFSRCHANGES. CXLICOFFBUTTONCHECK bleibt unveraendert
# (Attribut-Launchpoints greifen auch bei setValue ueber REST).
#
# Aufruf:  POST /maximo/api/script/CXLICOFFAPI   (oder GET mit Query-Parametern)
#   action=start                         -> offene Entwurfs-SR des Users holen/anlegen + load
#   action=load    ticketid=...          -> Tabellen YES/NO (bei Bedarf befuellen) zurueckgeben
#   action=set     ticketid, table, id, field, value  -> eine Zeile Ja/Nein setzen
#   action=mark    ticketid, table, ids, field        -> markierte Zeilen auf Ja/Nein
#   action=save    ticketid              -> Zeilen zwischen YES/NO verschieben, neu laden
#   action=submit  ticketid              -> auswerten, CXLICDATA aktualisieren, SR abschliessen
#
#   table = YES | NO,  field = YES | NO,  ids = "1,2,3" oder JSON-Array
#
# Keine Abhaengigkeit zu LIB_GENERAL / BAEXTERROR, kein Python-json (Jython).

from psdi.server import MXServer
from psdi.mbo import SqlFormat
from com.ibm.json.java import JSONObject, JSONArray
from java.lang import Throwable
import sys

CFG = {
    "title":         u"LicOff Demo",   # SR.DESCRIPTION der Entwurfs-SR
    "draftStatus":   u"NEW",           # Status der Arbeits-SR waehrend der Bearbeitung
    "submitStatus":  u"APPR",          # Status nach dem Absenden (None = nicht aendern)
    "checkOwner":    True,             # nur eigene SR (AFFECTEDPERSON/REPORTEDBY) bearbeiten
}

TABLES = {
    u"YES": (u"CXLICOFF_YES", u"CXLICOFF_YESID"),
    u"NO":  (u"CXLICOFF_NO",  u"CXLICOFF_NOID"),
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

def toBool(v):
    if isinstance(v, bool):
        return v
    return unicode(v).strip().lower() in (u"1", u"true", u"y", u"yes", u"ja")

def toIdList(v):
    ids = []
    if v is None:
        return ids
    if isinstance(v, JSONArray):
        for i in range(v.size()):
            ids.append(int(unicode(v.get(i))))
        return ids
    for part in unicode(v).split(u","):
        part = part.strip()
        if part:
            ids.append(int(part))
    return ids

def tableDef(name):
    key = unicode(name or u"").strip().upper()
    if key not in TABLES:
        raise Exception(u"Unbekannte Tabelle '{}' (erlaubt: YES, NO)".format(key))
    return TABLES[key]

def fieldName(name):
    key = unicode(name or u"").strip().upper()
    if key not in (u"YES", u"NO"):
        raise Exception(u"Unbekanntes Feld '{}' (erlaubt: YES, NO)".format(key))
    return key


# ---------------------------------------------------------------- SR-Zugriff

def myPersonId():
    return userInfo.getPersonId()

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
        me = myPersonId()
        if me not in (sr.getString("AFFECTEDPERSON"), sr.getString("REPORTEDBY")):
            srSet.cleanup()
            raise Exception(u"Service Request {} gehoert nicht zum angemeldeten Benutzer".format(ticketid))
    return srSet

def findOrCreateDraft():
    me = myPersonId()
    srSet = mxServer.getMboSet("SR", userInfo)
    sf = SqlFormat(userInfo, "affectedperson = :1 and description = :2 and status = :3 and historyflag = 0")
    sf.setObject(1, "SR", "AFFECTEDPERSON", me)
    sf.setObject(2, "SR", "DESCRIPTION", CFG["title"])
    sf.setObject(3, "SR", "STATUS", CFG["draftStatus"])
    srSet.setWhere(sf.format())
    srSet.setOrderBy("reportdate desc")
    srSet.reset()
    sr = srSet.moveFirst()
    if sr is None:
        sr = srSet.add()
        sr.setValue("DESCRIPTION", CFG["title"])
        sr.setValue("AFFECTEDPERSON", me)
        sr.setValue("REPORTEDBY", me)
        srSet.save()
        sr = srSet.moveFirst()
    ticketid = sr.getString("TICKETID")
    srSet.cleanup()
    return ticketid


# ---------------------------------------------------------------- Fachlogik

def addRow(addSet, ticketid, cxlicdataid, description, yes, no, modified):
    td = addSet.addAtEnd()
    td.setValue("TICKETID", ticketid)
    td.setValue("CXLICDATAID", cxlicdataid)
    td.setValue("DESCRIPTION", description)
    td.setValue("YES", yes, td.NOACTION)
    td.setValue("NO", no, td.NOACTION)
    td.setValue("MODIFIED", modified)

def prepopulate(srSet):
    # ehem. CXLICOFFNEWSR - nur wenn die Arbeitstabellen noch leer sind
    sr = srSet.moveFirst()
    ticketid = sr.getString("TICKETID")
    yesSet = sr.getMboSet("CXLICOFF_YES")
    noSet = sr.getMboSet("CXLICOFF_NO")
    if not (yesSet.isEmpty() and noSet.isEmpty()):
        return False
    dataSet = sr.getMboSet("CXLICDATA")
    dataMbo = dataSet.moveFirst()
    while dataMbo:
        target = noSet if (dataMbo.getBoolean("NO") and not dataMbo.getBoolean("YES")) else yesSet
        addRow(target, ticketid, dataMbo.getInt("CXLICDATAID"), dataMbo.getString("DESCRIPTION"),
               dataMbo.getBoolean("YES"), dataMbo.getBoolean("NO"), False)
        dataMbo = dataSet.moveNext()
    srSet.save()
    return True

def rowsToJson(mboSet, idAttr):
    arr = JSONArray()
    m = mboSet.moveFirst()
    while m:
        row = JSONObject()
        row.put("id", m.getInt(idAttr))
        row.put("cxlicdataid", m.getInt("CXLICDATAID"))
        row.put("description", m.getString("DESCRIPTION"))
        row.put("yes", m.getBoolean("YES"))
        row.put("no", m.getBoolean("NO"))
        row.put("modified", m.getBoolean("MODIFIED"))
        arr.add(row)
        m = mboSet.moveNext()
    return arr

def stateJson(srSet):
    sr = srSet.moveFirst()
    state = JSONObject()
    state.put("ticketid", sr.getString("TICKETID"))
    state.put("status", sr.getString("STATUS"))
    yesSet = sr.getMboSet("CXLICOFF_YES")
    yesSet.reset()
    noSet = sr.getMboSet("CXLICOFF_NO")
    noSet.reset()
    state.put("yes", rowsToJson(yesSet, "CXLICOFF_YESID"))
    state.put("no", rowsToJson(noSet, "CXLICOFF_NOID"))
    return state

def setValues(srSet, table, ids, field, value):
    # ehem. CXLICSRUPDATESEL + Einzelklick. setValue ohne NOACTION, damit
    # CXLICOFFBUTTONCHECK das jeweils andere Feld zuruecksetzt.
    rel, idAttr = tableDef(table)
    field = fieldName(field)
    wanted = set(ids)
    sr = srSet.moveFirst()
    rowSet = sr.getMboSet(rel)
    changed = 0
    m = rowSet.moveFirst()
    while m:
        if m.getInt(idAttr) in wanted:
            m.setValue(field, value)
            m.setValue("MODIFIED", True)
            changed += 1
        m = rowSet.moveNext()
    srSet.save()
    return changed

def moveRows(srSet):
    # ehem. CXLICSRSAVE - Zeilen in die passende Tabelle verschieben.
    # MODIFIED wird bei set/mark sofort gesetzt, daher statt isModified() darauf pruefen.
    sr = srSet.moveFirst()
    yesSet = sr.getMboSet("CXLICOFF_YES")
    noSet = sr.getMboSet("CXLICOFF_NO")
    moved = 0
    m = yesSet.moveFirst()
    while m:
        if m.getBoolean("MODIFIED") and m.getBoolean("NO"):
            addRow(noSet, m.getString("TICKETID"), m.getInt("CXLICDATAID"), m.getString("DESCRIPTION"),
                   m.getBoolean("YES"), m.getBoolean("NO"), True)
            m.delete()
            moved += 1
        m = yesSet.moveNext()
    m = noSet.moveFirst()
    while m:
        if m.getBoolean("MODIFIED") and m.getBoolean("YES") and not m.toBeAdded():
            addRow(yesSet, m.getString("TICKETID"), m.getInt("CXLICDATAID"), m.getString("DESCRIPTION"),
                   m.getBoolean("YES"), m.getBoolean("NO"), True)
            m.delete()
            moved += 1
        m = noSet.moveNext()
    srSet.save()
    return moved

def updateData(cxlicdataid, yes, no):
    dataSet = mxServer.getMboSet("CXLICDATA", userInfo)
    try:
        sf = SqlFormat(userInfo, "cxlicdataid = :1")
        sf.setInt(1, cxlicdataid)
        dataSet.setWhere(sf.format())
        dataSet.reset()
        if dataSet.isEmpty():
            raise Exception(u"CXLICDATA {} nicht gefunden".format(cxlicdataid))
        d = dataSet.moveFirst()
        d.setValue("YES", yes)
        d.setValue("NO", no)
        dataSet.save()
    finally:
        dataSet.cleanup()

def submit(srSet):
    # ehem. CXLICOFFSRCHANGES
    sr = srSet.moveFirst()
    ld = []
    count = 0
    for label, rel in ((u"From Yes Table", u"CXLICOFF_YES"), (u"From No Table", u"CXLICOFF_NO")):
        if ld:
            ld.append(u"")
        ld.append(u"<b>{}</b>:".format(label))
        rowSet = sr.getMboSet(rel)
        m = rowSet.moveFirst()
        while m:
            if m.getBoolean("MODIFIED"):
                text = u"Set to Nothing"
                if m.getBoolean("YES"):
                    text = u"Set to Yes"
                if m.getBoolean("NO"):
                    text = u"Set to No"
                updateData(m.getInt("CXLICDATAID"), m.getBoolean("YES"), m.getBoolean("NO"))
                ld.append(u"{} - {}".format(m.getString("DESCRIPTION"), text))
                count += 1
            m = rowSet.moveNext()
    sr.setValue("DESCRIPTION_LONGDESCRIPTION", u"<br />\n".join(ld))
    srSet.save()
    if CFG["submitStatus"]:
        sr = srSet.moveFirst()
        sr.changeStatus(CFG["submitStatus"], mxServer.getDate(), u"CXLICOFF submit")
        srSet.save()
    return count


# ---------------------------------------------------------------- Dispatcher

result = JSONObject()
srSet = None
try:
    action = unicode(param("action", u"load")).strip().lower()
    result.put("action", action)

    if action == u"start":
        ticketid = findOrCreateDraft()
    else:
        ticketid = param("ticketid")
        if not ticketid:
            raise Exception(u"Parameter 'ticketid' fehlt")

    srSet = getSrSet(ticketid)

    if action in (u"start", u"load"):
        result.put("prepopulated", prepopulate(srSet))
    elif action == u"set":
        ids = toIdList(param("id"))
        result.put("changed", setValues(srSet, param("table"), ids, param("field"), toBool(param("value", True))))
    elif action == u"mark":
        ids = toIdList(param("ids"))
        result.put("changed", setValues(srSet, param("table"), ids, param("field"), True))
    elif action == u"save":
        result.put("moved", moveRows(srSet))
    elif action == u"submit":
        result.put("submitted", submit(srSet))
    else:
        raise Exception(u"Unbekannte action '{}'".format(action))

    srSet.reset()
    result.put("state", stateJson(srSet))
    result.put("ok", True)
except (Throwable, Exception) as e:
    result.put("ok", False)
    result.put("error", unicode(e))
    service.log(u"CXLICOFFAPI Fehler: {}".format(unicode(e)))
finally:
    if srSet is not None:
        srSet.cleanup()

responseBody = result.serialize(True)
