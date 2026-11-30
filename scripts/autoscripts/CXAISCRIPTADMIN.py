# Jython Script for Maximo 9.2
# Name: CXAISCRIPTADMIN
# Beschreibung: MCP-Tool zum Lesen/Anlegen/Aendern von Automation Scripts (Bootstrap fuer KI-Zugriff)
# Version 0.2 (2026-11-30): unicode-sichere Parameter (Umlaute in source)
#
# Einrichtung (einmalig, manuell in "Automatisierungsscripts"):
#   - Script ohne Startpunkt anlegen, Sprache jython, Name CXAISCRIPTADMIN
#   - Feld "MCP Tool" (aitool) aktivieren
#   - Variablen (Typ IN, Bindungstyp LITERAL, Datentyp ALN, Wert leer):
#       action, script, filter, source, description, language, aitool, active, loglevel, dryrun
#   - Ausgabe kommt als JSON ueber responseBody.
#
# Aktionen:
#   list    filter=<Teil des Namens, optional>          -> Name, Beschreibung, Sprache, Status, aitool
#   get     script=<NAME>                               -> Quelltext, Variablen, Startpunkte
#   save    script, source, [description, language, aitool, loglevel], dryrun=1|0
#           legt an oder aktualisiert; liefert den alten Quelltext als Backup zurueck
#   setactive script, active=1|0, dryrun=1|0
#
# Schreibende Aktionen laufen standardmaessig als Probelauf (dryrun=1).

from psdi.server import MXServer
from com.ibm.json.java import JSONObject, JSONArray

def _param(name, default=None):
    """Parameter aus Script-Variable, Query-Parameter oder JSON-Body lesen."""
    g = globals()
    v = g.get(name)
    if v is not None and unicode(v) != "":
        return v
    try:
        r = g.get("request")
        if r is not None:
            q = r.getQueryParam(name)
            if q is not None and unicode(q) != "":
                return q
    except Exception:
        pass
    try:
        b = g.get("requestBody")
        if b:
            o = JSONObject.parse(b)
            if o.containsKey(name):
                return o.get(name)
    except Exception:
        pass
    return default

def _bool(v, default=False):
    if v is None or unicode(v) == "":
        return default
    return unicode(v).strip().lower() in ("1", "true", "yes", "y", "ja")

out = JSONObject()
mx = MXServer.getMXServer()
ui = mx.getSystemUserInfo()
action = (_param("action", "list") or "list").lower()
name = (_param("script", "") or "").upper()
dryrun = _bool(_param("dryrun"), True)
out.put("action", action)
out.put("dryrun", dryrun)

scripts = None
try:
    scripts = mx.getMboSet("AUTOSCRIPT", ui)

    if action == "list":
        flt = (_param("filter", "") or "").upper().replace("'", "''")
        scripts.setWhere("autoscript like '%" + flt + "%'" if flt else "1=1")
        scripts.setOrderBy("autoscript")
        scripts.reset()
        arr = JSONArray()
        s = scripts.moveFirst()
        n = 0
        while s and n < 500:
            o = JSONObject()
            o.put("script", s.getString("AUTOSCRIPT"))
            o.put("description", s.getString("DESCRIPTION"))
            o.put("language", s.getString("SCRIPTLANGUAGE"))
            o.put("status", s.getString("STATUS"))
            o.put("active", s.getBoolean("ACTIVE"))
            try:
                o.put("aitool", s.getBoolean("AITOOL"))
            except Exception:
                pass
            arr.add(o)
            n += 1
            s = scripts.moveNext()
        out.put("count", n)
        out.put("scripts", arr)

    elif action == "get":
        scripts.setWhere("autoscript = '" + name.replace("'", "''") + "'")
        scripts.reset()
        s = scripts.moveFirst()
        if not s:
            raise Exception("Script nicht gefunden: " + name)
        out.put("script", s.getString("AUTOSCRIPT"))
        out.put("description", s.getString("DESCRIPTION"))
        out.put("language", s.getString("SCRIPTLANGUAGE"))
        out.put("status", s.getString("STATUS"))
        out.put("loglevel", s.getString("LOGLEVEL"))
        out.put("source", s.getString("SOURCE"))
        try:
            out.put("aitool", s.getBoolean("AITOOL"))
        except Exception:
            pass
        vars_ = JSONArray()
        vs = s.getMboSet("AUTOSCRIPTVARS")
        v = vs.moveFirst()
        while v:
            o = JSONObject()
            for a in ("VARNAME", "VARTYPE", "VARBINDINGTYPE", "VARBINDINGVALUE", "LITERALDATATYPE", "DESCRIPTION"):
                o.put(a.lower(), v.getString(a))
            vars_.add(o)
            v = vs.moveNext()
        out.put("variables", vars_)
        lps = JSONArray()
        ls = s.getMboSet("SCRIPTLAUNCHPOINT")
        l = ls.moveFirst()
        while l:
            o = JSONObject()
            for a in ("LAUNCHPOINTNAME", "LAUNCHPOINTTYPE", "OBJECTNAME", "ATTRIBUTENAME", "ACTIONNAME", "CONDITION", "DESCRIPTION"):
                o.put(a.lower(), l.getString(a))
            o.put("active", l.getBoolean("ACTIVE"))
            lps.add(o)
            l = ls.moveNext()
        out.put("launchpoints", lps)

    elif action == "save":
        src = _param("source")
        if not name or src is None:
            raise Exception("Parameter 'script' und 'source' sind Pflicht")
        scripts.setWhere("autoscript = '" + name.replace("'", "''") + "'")
        scripts.reset()
        s = scripts.moveFirst()
        out.put("created", s is None)
        if s:
            out.put("previousSource", s.getString("SOURCE"))
        if not dryrun:
            if s is None:
                s = scripts.add()
                s.setValue("AUTOSCRIPT", name)
                s.setValue("SCRIPTLANGUAGE", _param("language", "jython"))
            elif _param("language"):
                s.setValue("SCRIPTLANGUAGE", _param("language"))
            if _param("description"):
                s.setValue("DESCRIPTION", _param("description"))
            if _param("loglevel"):
                s.setValue("LOGLEVEL", _param("loglevel"))
            if _param("aitool") is not None and unicode(_param("aitool")) != "":
                s.setValue("AITOOL", _bool(_param("aitool")))
            s.setValue("SOURCE", src)
            scripts.save()
            out.put("saved", True)
        else:
            out.put("saved", False)
            out.put("hint", "Probelauf. Mit dryrun=0 wiederholen, um zu speichern.")

    elif action == "setactive":
        scripts.setWhere("autoscript = '" + name.replace("'", "''") + "'")
        scripts.reset()
        s = scripts.moveFirst()
        if not s:
            raise Exception("Script nicht gefunden: " + name)
        out.put("activeBefore", s.getBoolean("ACTIVE"))
        if not dryrun:
            s.setValue("ACTIVE", _bool(_param("active"), True))
            scripts.save()
            out.put("saved", True)

    else:
        raise Exception("Unbekannte action: " + action + " (list|get|save|setactive)")

    out.put("ok", True)
except Exception, e:
    out.put("ok", False)
    out.put("error", unicode(e))
finally:
    if scripts is not None:
        scripts.cleanup()

responseBody = out.serialize(True)
