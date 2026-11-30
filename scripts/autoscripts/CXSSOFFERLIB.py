# =============================================================================
# CXSSOFFERLIB - Bibliothek: Analyse und Reparatur von Service-Catalog-Angeboten
#                (aus Maximo IT 9.1 / Self Service Center) fuer die neue
#                Self-Serve-App in Maximo IT 9.2
#
# Wird NICHT direkt als MCP-Tool veroeffentlicht, sondern nur aufgerufen ueber:
#   service.invokeScript("CXSSOFFERLIB", "analyze", [userInfo, service, paramsJson])
#   service.invokeScript("CXSSOFFERLIB", "fix",     [userInfo, service, paramsJson])
# Beide Funktionen liefern einen JSON-String zurueck.
#
# Sprache: Python (Jython 2.7) | Keine Launch Points | Status: Aktiv
# =============================================================================
import sys

from java.lang import Throwable, String as JString
from java.util.regex import Pattern
from com.ibm.json.java import JSONObject, JSONArray
from java.util import Date
from java.io import StringReader
from javax.xml.parsers import DocumentBuilderFactory
from org.xml.sax import InputSource
from psdi.server import MXServer
from psdi.mbo import MboConstants, SqlFormat
from psdi.util.logging import MXLoggerFactory

LIB_VERSION = "1.0.4"

# -----------------------------------------------------------------------------
# Konfiguration
# Objekt-/Attributnamen werden zur Laufzeit gegen MAXOBJECT/MAXATTRIBUTE
# aufgeloest. Der erste existierende Kandidat gewinnt. Mit mode=inspect im
# Analyse-Tool siehst du, was tatsaechlich aufgeloest wurde - passe die Listen
# hier an, falls in deiner Umgebung andere Namen verwendet werden.
# -----------------------------------------------------------------------------
CFG = {
    "offeringObject":       ["PMSCOFFERING"],
    "offeringExtObject":    ["PMSCOFFERINGEXT", "PMSCOFFEREXT"],
    "specObject":           ["ITEMSPEC"],
    "catalogObject":        ["PMSCCATALOG"],
    "catalogLinkPattern":   "PMSC%",
    "catalogKeyAttr":       ["CATALOGNUM", "PMSCCATALOGNUM", "CATALOGID", "CATALOG"],
    "presentationTypeAttr": ["PRESENTATIONTYPE", "PRESENTATION", "PMSCPRESENTATIONTYPE",
                             "DIALOGTYPE", "CUSTOMPRESENTATION"],
    "dialogIdAttr":         ["DIALOGID", "PMSCDIALOGID", "PRESENTATIONDIALOG", "CUSTOMDIALOG"],
    "specHiddenAttr":       ["HIDDEN", "ISHIDDEN", "PMSCHIDDEN"],
    "specMandatoryAttr":    ["MANDATORY", "ISMANDATORY"],
    "specDomainAttr":       ["DOMAINID"],
    "specValueAttrs":       ["ALNVALUE", "NUMVALUE", "TABLEVALUE"],
    "presentationApp":      "PMSCOFFER",
    "scriptObjectsLike":    ["PMSC%", "ITEMSPEC"],
    "defaultStatusFilter":  "ACTIVE",
    "defaultMaxResults":    50,
}

# Steuerelemente, die Self Serve in Angebotsdialogen verarbeitet. Quelle: Analyse des Self-Serve-Bundles
# (translateWidgetIntoField), siehe docs/self-serve-dialog-parser.md. Nicht enthalten (werden ignoriert):
# pushbutton, helpgrid und alles andere ("Unknown element type").
SS_KNOWN_TAGS = set([
    # Struktur / Datenquellen
    "dialog", "section", "sectionrow", "sectioncol", "tab", "tabgroup", "buttongroup",
    "datasrc", "paramvalues", "paramvalue", "defaultvalue",
    # Felder
    "textbox", "sctextbox", "multiparttextbox", "multilinetextbox", "scmultilinetextbox",
    "checkbox", "sccheckbox", "combobox", "sccombobox", "richtexteditor", "richtextviewer",
    # Anzeige und eingebaute Aktionen
    "statictext", "srmpushbutton", "recordimage", "image", "hyperlink", "attachments", "blankline",
    # Tabellen
    "table", "tablebody", "tablecol",
])
# addtofav/deletefav/rateoffering/pmscsh_viewattachments sind eingebaute Aktionen (Self Serve zeigt die Buttons,
# siehe docs/self-serve-dialog-parser.md und Screenshot CXJUMP).
SS_OK_EVENTS = set(["dialogok", "dialogcancel", "dialogclose", "addrow", "toggledeleterow",
                    "addtofav", "deletefav", "rateoffering", "pmscsh_viewattachments"])

# Muster in Skripten, die nur in der klassischen UI (SSC / Webclient) funktionieren
CLASSIC_UI_PATTERNS = [
    (r"WebClientSession|getWebClientSession|getWebclientSession", "Zugriff auf die Webclient-Session"),
    (r"psdi\.webclient", "Import von psdi.webclient-Klassen (DataBeans/Controls)"),
    (r"\bDataBean\b|getDataBean", "DataBean-Zugriff"),
    (r"yncuserinput|\byncerror\b", "Ja/Nein/Abbrechen-Dialoge (service.yncuserinput)"),
    (r"sendEvent\(|\.showMessageBox\(", "UI-Events/MessageBoxen der klassischen UI"),
]

# PRESENTATION_DEFAULT ist bewusst nicht mehr dabei: Es verwirft den Custom-Dialog und ist keine Migration.
FIXABLE = ["HIDDEN_MANDATORY"]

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


def _find(regex, text):
    """re.search-Ersatz ueber java.util.regex"""
    return Pattern.compile(regex).matcher(text or u"").find()


# -----------------------------------------------------------------------------
# Fehlerbehandlung (eigenstaendig, ohne externe Bibliothek)
# Schreibt in den Maximo-Log-Kategorie maximo.script.CXSSOFFERLIB
# -----------------------------------------------------------------------------
_LOG = MXLoggerFactory.getLogger("maximo.script.CXSSOFFERLIB")


def handleException(svc, err, throwException=False, additionalInfo=None, printStackTrace=True):
    try:
        text = "%s: %s" % (additionalInfo or "CXSSOFFERLIB", _msg(err))
        if isinstance(err, Throwable):
            _LOG.error(text, err)
        else:
            tb = sys.exc_info()[2]
            if printStackTrace and tb is not None:
                while tb.tb_next is not None:
                    tb = tb.tb_next
                text += " (Zeile %s)" % tb.tb_lineno
            _LOG.error(text)
    except (Throwable, Exception):
        pass
    if throwException:
        raise err


def _msg(e):
    try:
        m = e.getMessage()
        if m:
            return unicode(m)
    except (Throwable, Exception):
        pass
    return unicode(e)


# -----------------------------------------------------------------------------
# Hilfsfunktionen
# -----------------------------------------------------------------------------
def _mx():
    return MXServer.getMXServer()


def _openSet(ui, obj, where):
    s = _mx().getMboSet(obj, ui)
    s.setWhere(where)
    s.reset()
    return s


def _close(s):
    try:
        if s is not None:
            s.close()
    except (Throwable, Exception):
        pass


def _sql(ui, expr, vals):
    """vals: Liste von (objekt, attribut, wert) fuer :1, :2, ..."""
    sf = SqlFormat(ui, expr)
    i = 1
    for (o, a, v) in vals:
        sf.setObject(i, o, a, v)
        i += 1
    return sf.format()


def _objectExists(ui, ctx, name):
    cache = ctx.setdefault("_objs", {})
    if name not in cache:
        s = None
        try:
            s = _openSet(ui, "MAXOBJECT", _sql(ui, "objectname=:1", [("MAXOBJECT", "OBJECTNAME", name)]))
            cache[name] = not s.isEmpty()
        finally:
            _close(s)
    return cache[name]


def _attrsOf(ui, ctx, obj):
    cache = ctx.setdefault("_attrs", {})
    if obj not in cache:
        res = {}
        s = None
        try:
            s = _openSet(ui, "MAXATTRIBUTE", _sql(ui, "objectname=:1", [("MAXATTRIBUTE", "OBJECTNAME", obj)]))
            m = s.moveFirst()
            while m is not None:
                res[m.getString("ATTRIBUTENAME").upper()] = {
                    "domainid": m.getString("DOMAINID"),
                    "maxtype": m.getString("MAXTYPE"),
                }
                m = s.moveNext()
        finally:
            _close(s)
        cache[obj] = res
    return cache[obj]


def _pick(attrs, candidates):
    for c in candidates:
        if c.upper() in attrs:
            return c.upper()
    return None


def _firstObj(ui, ctx, candidates):
    for c in candidates:
        if _objectExists(ui, ctx, c):
            return c
    return None


def _domainExists(ui, ctx, domainid):
    cache = ctx.setdefault("_domains", {})
    key = domainid.upper()
    if key not in cache:
        s = None
        try:
            s = _openSet(ui, "MAXDOMAIN", _sql(ui, "domainid=:1", [("MAXDOMAIN", "DOMAINID", key)]))
            m = s.moveFirst()
            cache[key] = m.getString("DOMAINTYPE") if m is not None else None
        finally:
            _close(s)
    return cache[key]


def _toInternal(domainid, value, mbo):
    if not domainid or not value:
        return value
    try:
        return _mx().getMaximoDD().getTranslator().toInternalString(domainid, value, mbo)
    except (Throwable, Exception):
        return value


def _toExternal(domainid, internal, mbo, fallback):
    if not domainid:
        return fallback
    try:
        return _mx().getMaximoDD().getTranslator().toExternalDefaultValue(domainid, internal, mbo)
    except (Throwable, Exception):
        return fallback


def _keyWhere(ui, obj, attrs, itemnum, itemsetid):
    if itemsetid and "ITEMSETID" in attrs:
        return _sql(ui, "itemnum=:1 and itemsetid=:2",
                    [(obj, "ITEMNUM", itemnum), (obj, "ITEMSETID", itemsetid)])
    return _sql(ui, "itemnum=:1", [(obj, "ITEMNUM", itemnum)])


# -----------------------------------------------------------------------------
# Umgebung aufloesen
# -----------------------------------------------------------------------------
def _env(ui, ctx):
    if "_env" in ctx:
        return ctx["_env"]
    env = {"notes": []}
    env["offeringObject"] = _firstObj(ui, ctx, CFG["offeringObject"])
    if env["offeringObject"] is None:
        raise Exception("Kein Angebotsobjekt gefunden (gesucht: %s)" % ", ".join(CFG["offeringObject"]))
    env["offeringAttrs"] = _attrsOf(ui, ctx, env["offeringObject"])
    env["extObject"] = _firstObj(ui, ctx, CFG["offeringExtObject"])
    env["extAttrs"] = _attrsOf(ui, ctx, env["extObject"]) if env["extObject"] else {}
    env["specObject"] = _firstObj(ui, ctx, CFG["specObject"])
    env["specAttrs"] = _attrsOf(ui, ctx, env["specObject"]) if env["specObject"] else {}
    env["catalogObject"] = _firstObj(ui, ctx, CFG["catalogObject"])
    env["catalogAttrs"] = _attrsOf(ui, ctx, env["catalogObject"]) if env["catalogObject"] else {}

    # Praesentationsfelder: erst auf dem Angebot, dann auf dem Erweiterungsobjekt suchen
    env["presTypeAttr"], env["presTypeObj"] = None, None
    env["dialogIdAttr"], env["dialogIdObj"] = None, None
    for (obj, attrs) in [(env["offeringObject"], env["offeringAttrs"]), (env["extObject"], env["extAttrs"])]:
        if obj is None:
            continue
        if env["presTypeAttr"] is None:
            a = _pick(attrs, CFG["presentationTypeAttr"])
            if a:
                env["presTypeAttr"], env["presTypeObj"] = a, obj
        if env["dialogIdAttr"] is None:
            a = _pick(attrs, CFG["dialogIdAttr"])
            if a:
                env["dialogIdAttr"], env["dialogIdObj"] = a, obj
    if env["presTypeAttr"] is None:
        env["notes"].append("Praesentationstyp-Attribut nicht gefunden - Dialogpruefung eingeschraenkt. CFG.presentationTypeAttr anpassen.")

    env["specHidden"] = _pick(env["specAttrs"], CFG["specHiddenAttr"])
    env["specMandatory"] = _pick(env["specAttrs"], CFG["specMandatoryAttr"])
    env["specDomain"] = _pick(env["specAttrs"], CFG["specDomainAttr"])
    env["specValues"] = [a for a in CFG["specValueAttrs"] if a in env["specAttrs"]]
    if env["specHidden"] is None:
        env["notes"].append("Kein 'hidden'-Attribut auf %s - Pruefung HIDDEN_MANDATORY uebersprungen." % env["specObject"])

    env["catalogLink"] = _resolveCatalogLink(ui, ctx, env)
    if env["catalogLink"] is None:
        env["notes"].append("Keine Katalog-Zuordnungstabelle gefunden - Katalogpruefung uebersprungen.")
    ctx["_env"] = env
    return env


def _resolveCatalogLink(ui, ctx, env):
    """Sucht ein persistentes PMSC*-Objekt mit ITEMNUM und einem Katalogschluessel."""
    s = None
    found = []
    try:
        s = _openSet(ui, "MAXOBJECT", _sql(ui, "objectname like :1 and persistent=1",
                                           [("MAXOBJECT", "OBJECTNAME", CFG["catalogLinkPattern"])]))
        m = s.moveFirst()
        while m is not None:
            name = m.getString("OBJECTNAME")
            if name not in (env["offeringObject"], env["catalogObject"], env["extObject"]):
                attrs = _attrsOf(ui, ctx, name)
                key = _pick(attrs, CFG["catalogKeyAttr"])
                if "ITEMNUM" in attrs and key:
                    found.append({"object": name, "catAttr": key,
                                  "hasItemset": "ITEMSETID" in attrs})
            m = s.moveNext()
    finally:
        _close(s)
    if not found:
        return None
    found.sort(key=lambda f: (0 if "CAT" in f["object"] else 1, len(f["object"])))
    return found[0]


# -----------------------------------------------------------------------------
# Praesentations-XML (Angebotsdialoge liegen in der App PMSCOFFER)
# -----------------------------------------------------------------------------
def _dialogs(ui, ctx):
    if "_dialogs" in ctx:
        return ctx["_dialogs"]
    d = {}
    s = None
    try:
        s = _openSet(ui, "MAXPRESENTATION", _sql(ui, "app=:1",
                                                 [("MAXPRESENTATION", "APP", CFG["presentationApp"])]))
        m = s.moveFirst()
        if m is not None:
            xml = m.getString("PRESENTATION")
            f = DocumentBuilderFactory.newInstance()
            f.setNamespaceAware(False)
            try:
                f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", True)
            except (Throwable, Exception):
                pass
            doc = f.newDocumentBuilder().parse(InputSource(StringReader(xml)))
            nl = doc.getElementsByTagName("dialog")
            for i in range(nl.getLength()):
                el = nl.item(i)
                d[el.getAttribute("id").upper()] = el
    finally:
        _close(s)
    ctx["_dialogs"] = d
    return d


def _inFirstTab(n):
    # True, wenn n unterhalb des ERSTEN <tab> einer <tabgroup> liegt (Belegt: Self-Serve-Bundle, siehe docs/self-serve-dialog-parser.md).
    p = n.getParentNode()
    while p is not None and p.getNodeType() == 1:
        if p.getTagName().lower() == "tab":
            tg = p.getParentNode()
            if tg is None or tg.getNodeType() != 1:
                return False
            kids = tg.getChildNodes()
            for j in range(kids.getLength()):
                k = kids.item(j)
                if k.getNodeType() == 1 and k.getTagName().lower() == "tab":
                    return k.isSameNode(p)
            return False
        p = p.getParentNode()
    return False


def _scanDialog(el):
    out = []
    unknown = set()
    bound = 0
    labeled = []
    # Beans stehen auf jedem Angebotsdialog (auch IBM-Standard) und stoeren Self Serve nicht -> nur INFO.
    if el.getAttribute("beanclass"):
        out.append(("INFO", "DIALOG_BEANCLASS",
                    "Dialog nutzt die Java-Bean '%s'. Self Serve ignoriert sie, kein Fehler." % el.getAttribute("beanclass"),
                    None, {"beanclass": el.getAttribute("beanclass")}))
    nodes = el.getElementsByTagName("*")
    for i in range(nodes.getLength()):
        n = nodes.item(i)
        tag = n.getTagName().lower()
        if tag not in SS_KNOWN_TAGS:
            unknown.add(tag)
        if n.getAttribute("beanclass"):
            out.append(("INFO", "CONTROL_BEANCLASS",
                        "Steuerelement '%s' (%s) nutzt beanclass '%s'. Self Serve ignoriert sie, kein Fehler." % (n.getAttribute("id"), tag, n.getAttribute("beanclass")),
                        None, {"control": n.getAttribute("id")}))
        if tag == "section" and n.getAttribute("label") and _inFirstTab(n):
            labeled.append(n.getAttribute("id"))
        ev = n.getAttribute("mxevent")
        if ev and ev.lower() not in SS_OK_EVENTS:
            out.append(("WARNING", "CUSTOM_EVENT",
                        "Steuerelement '%s' loest das Event '%s' aus - in Self Serve ohne Wirkung." % (n.getAttribute("id"), ev),
                        None, {"control": n.getAttribute("id"), "event": ev}))
        da = n.getAttribute("dataattribute")
        if da:
            bound += 1
            if "LONGDESCRIPTION" in da.upper():
                out.append(("INFO", "LONGDESC_BINDING",
                            "Feld '%s' ist an %s gebunden (in aelteren Staenden auf 255 Zeichen gekuerzt, APAR DT454189)." % (n.getAttribute("id"), da),
                            None, {"control": n.getAttribute("id")}))
    # Self Serve liest offeringAttributesMetadata.fields[<Array der Sections ohne Reiterzuordnung>].label.
    # Belegt per Browser-Test (docs/self-serve-dialog-parser.md): 3 Labels im ersten Reiter -> Fehler, 1 Label -> kein Fehler.
    # Die Schwelle ">1" ist daraus vorsichtig abgeleitet; 2 Labels wurden nicht getestet.
    if len(labeled) > 1:
        out.append(("ERROR", "SECTION_LABEL_FIRST_TAB",
                    "Der erste Reiter hat %d Sections mit label (%s). Self Serve bricht damit mit \"Cannot read properties of undefined (reading 'label')\" ab. Labels entfernen und je ein statictext verwenden (Dialog-Kopie)." % (len(labeled), ", ".join(labeled)),
                    None, {"sections": labeled}))
    if unknown:
        out.append(("WARNING", "UNSUPPORTED_CONTROLS",
                    "Steuerelemente, die Self Serve evtl. nicht rendert: %s" % ", ".join(sorted(unknown)),
                    None, {"tags": sorted(unknown)}))
    if bound == 0:
        out.append(("WARNING", "DIALOG_NO_FIELDS",
                    "Der Dialog enthaelt keine an Attribute gebundenen Felder.", "PRESENTATION_DEFAULT", {}))
    return out


# -----------------------------------------------------------------------------
# Skripte (Validierung / Vorbelegung)
# -----------------------------------------------------------------------------
def _scripts(ui, ctx):
    if "_scripts" in ctx:
        return ctx["_scripts"]
    lpScripts = set()
    s = None
    try:
        conds = " or ".join(["objectname like '%s'" % o.replace("'", "''") for o in CFG["scriptObjectsLike"]])
        s = _openSet(ui, "SCRIPTLAUNCHPOINT", "active=1 and (%s)" % conds)
        m = s.moveFirst()
        while m is not None:
            lpScripts.add(m.getString("AUTOSCRIPT").upper())
            m = s.moveNext()
    finally:
        _close(s)
    src = {}
    s = None
    try:
        s = _openSet(ui, "AUTOSCRIPT", "upper(status)='ACTIVE'")
        m = s.moveFirst()
        while m is not None:
            src[m.getString("AUTOSCRIPT").upper()] = m.getString("SOURCE") or ""
            m = s.moveNext()
    finally:
        _close(s)
    ctx["_scripts"] = {"lp": lpScripts, "src": src}
    return ctx["_scripts"]


def _scanScripts(ui, ctx, itemnum):
    out = []
    sc = _scripts(ui, ctx)
    pat = Pattern.compile(u"(?<![A-Za-z0-9_])" + Pattern.quote(itemnum) + u"(?![A-Za-z0-9_])")
    related = [n for (n, code) in sc["src"].items() if pat.matcher(code).find()]
    for name in sorted(set(related) | sc["lp"]):
        code = sc["src"].get(name, "")
        hits = [label for (rx, label) in CLASSIC_UI_PATTERNS if _find(rx, code)]
        if hits and (name in related or name in sc["lp"]):
            out.append(("WARNING", "SCRIPT_CLASSIC_UI",
                        "Skript %s nutzt Funktionen der klassischen UI: %s" % (name, "; ".join(hits)),
                        None, {"script": name, "mentionsOffering": name in related}))
    if related:
        out.append(("INFO", "RELATED_SCRIPTS",
                    "Skripte, die dieses Angebot referenzieren: %s" % ", ".join(sorted(related)),
                    None, {"scripts": sorted(related)}))
    return out


# -----------------------------------------------------------------------------
# Einzelanalyse
# -----------------------------------------------------------------------------
def _presentation(ui, ctx, env, off, ext):
    def src(objname):
        if objname == env["offeringObject"]:
            return off
        return ext
    info = {"type": None, "isCustom": False, "dialogId": None, "dialogIdSource": None}
    if env["presTypeAttr"]:
        m = src(env["presTypeObj"])
        if m is not None:
            meta = (env["offeringAttrs"] if m is off else env["extAttrs"]).get(env["presTypeAttr"], {})
            if meta.get("maxtype") == "YORN":
                info["isCustom"] = m.getBoolean(env["presTypeAttr"])
                info["type"] = "CUSTOM" if info["isCustom"] else "DEFAULT"
            else:
                v = m.getString(env["presTypeAttr"])
                info["type"] = v
                info["isCustom"] = "CUSTOM" in (_toInternal(meta.get("domainid"), v, m) or "").upper()
    if env["dialogIdAttr"]:
        m = src(env["dialogIdObj"])
        if m is not None:
            info["dialogId"] = m.getString(env["dialogIdAttr"]) or None
            if info["dialogId"]:
                info["dialogIdSource"] = "%s.%s" % (env["dialogIdObj"], env["dialogIdAttr"])
    if not info["dialogId"]:
        # Fallback: Attribut suchen, dessen Wert einer Dialog-ID aus PMSCOFFER entspricht
        dlgs = _dialogs(ui, ctx)
        for (obj, attrs, m) in [(env["offeringObject"], env["offeringAttrs"], off), (env["extObject"], env["extAttrs"], ext)]:
            if m is None or info["dialogId"]:
                continue
            for a in sorted(attrs.keys()):
                if a.endswith("LONGDESCRIPTION") or attrs[a].get("maxtype") not in ("ALN", "UPPER", "LOWER"):
                    continue
                v = m.getString(a)
                if v and v.upper() in dlgs:
                    info["dialogId"] = v
                    info["dialogIdSource"] = "%s.%s (automatisch erkannt)" % (obj, a)
                    break
    if info["type"] is None and info["dialogId"]:
        info["isCustom"] = True
    return info


def _analyzeOne(ui, ctx, env, off, withScripts):
    F = []

    def add(t):
        sev, code, msg, fix, data = t
        F.append({"severity": sev, "code": code, "message": msg, "fix": fix, "data": data})

    itemnum = off.getString("ITEMNUM")
    itemsetid = off.getString("ITEMSETID") if "ITEMSETID" in env["offeringAttrs"] else None
    status = off.getString("STATUS") if "STATUS" in env["offeringAttrs"] else None
    statusInt = _toInternal(env["offeringAttrs"].get("STATUS", {}).get("domainid"), status, off)

    ext = None
    if env["extObject"]:
        es = off.getMboSet("$CXSSEXT", env["extObject"], _keyWhere(ui, env["extObject"], env["extAttrs"], itemnum, itemsetid))
        ext = es.moveFirst()

    # 1) Status
    if statusInt and statusInt.upper() != "ACTIVE":
        add(("WARNING", "OFFERING_NOT_ACTIVE", "Angebot hat Status %s - Self Serve zeigt nur aktive Angebote." % status, None, {"status": status}))

    # 2) Katalogzuordnung
    cl = env["catalogLink"]
    catalogs = [] if cl else None
    if not cl:
        add(("INFO", "CATALOG_NOT_CHECKED", "Katalogzuordnung nicht geprueft: Zuordnungstabelle nicht gefunden (siehe notes).", None, {}))
    if cl:
        w = _sql(ui, "itemnum=:1", [(cl["object"], "ITEMNUM", itemnum)])
        if itemsetid and cl["hasItemset"]:
            w += " and " + _sql(ui, "itemsetid=:1", [(cl["object"], "ITEMSETID", itemsetid)])
        cs = off.getMboSet("$CXSSCAT", cl["object"], w)
        m = cs.moveFirst()
        while m is not None:
            catalogs.append(m.getString(cl["catAttr"]))
            m = cs.moveNext()
        if not catalogs:
            add(("ERROR", "NOT_IN_CATALOG", "Angebot ist keinem Katalog zugeordnet - in Self Serve nicht auffindbar.", None, {}))
        elif env["catalogObject"] and "STATUS" in env["catalogAttrs"]:
            catKey = _pick(env["catalogAttrs"], CFG["catalogKeyAttr"])
            if catKey:
                for c in catalogs:
                    cs2 = off.getMboSet("$CXSSCATH_" + Pattern.compile(u"\\W").matcher(c).replaceAll(u"_"), env["catalogObject"],
                                        _sql(ui, catKey.lower() + "=:1", [(env["catalogObject"], catKey, c)]))
                    cm = cs2.moveFirst()
                    if cm is not None:
                        cst = cm.getString("STATUS")
                        cint = _toInternal(env["catalogAttrs"]["STATUS"].get("domainid"), cst, cm)
                        if cint and cint.upper() != "ACTIVE":
                            add(("WARNING", "CATALOG_NOT_ACTIVE", "Katalog %s hat Status %s." % (c, cst), None, {"catalog": c}))

    # 3) Spezifikationsattribute
    specs = []
    if env["specObject"]:
        ss = off.getMboSet("$CXSSSPEC", env["specObject"], _keyWhere(ui, env["specObject"], env["specAttrs"], itemnum, itemsetid))
        m = ss.moveFirst()
        while m is not None:
            attrid = m.getString("ASSETATTRID") if "ASSETATTRID" in env["specAttrs"] else "?"
            hasDefault = any([not m.isNull(a) for a in env["specValues"]])
            sp = {"assetattrid": attrid}
            if env["specMandatory"]:
                sp["mandatory"] = m.getBoolean(env["specMandatory"])
            if env["specHidden"]:
                sp["hidden"] = m.getBoolean(env["specHidden"])
            if env["specDomain"] and not m.isNull(env["specDomain"]):
                dom = m.getString(env["specDomain"])
                sp["domainid"] = dom
                dtype = _domainExists(ui, ctx, dom)
                if dtype is None:
                    add(("ERROR", "SPEC_DOMAIN_MISSING", "Attribut %s verweist auf die Domaene %s, die nicht existiert." % (attrid, dom), None, {"assetattrid": attrid, "domainid": dom}))
                elif dtype.upper() == "TABLE":
                    add(("INFO", "SPEC_TABLE_DOMAIN", "Attribut %s nutzt die TABLE-Domaene %s (Validierung erst mit APAR DT448154)." % (attrid, dom), None, {"assetattrid": attrid}))
            if sp.get("mandatory") and sp.get("hidden") and not hasDefault:
                add(("ERROR", "HIDDEN_MANDATORY",
                     "Attribut %s ist Pflicht, aber ausgeblendet und ohne Vorgabewert - Absenden in Self Serve blockiert." % attrid,
                     "HIDDEN_MANDATORY", {"assetattrid": attrid}))
            specs.append(sp)
            m = ss.moveNext()

    # 4) Praesentation / Angebotsdialog
    pres = _presentation(ui, ctx, env, off, ext)
    if pres["isCustom"]:
        if not pres["dialogId"] and env["dialogIdAttr"] is None:
            add(("WARNING", "DIALOG_ID_UNRESOLVED",
                 "Praesentation ist 'Benutzerdefiniert', aber das Attribut fuer die Dialog-ID ist unbekannt und kein Attributwert entspricht einem Dialog in %s. Mit mode=inspect pruefen und CFG.dialogIdAttr ergaenzen." % CFG["presentationApp"],
                 None, {"candidates": CFG["dialogIdAttr"]}))
        elif not pres["dialogId"]:
            add(("ERROR", "DIALOG_ID_EMPTY", "Praesentation ist 'Benutzerdefiniert', aber %s.%s ist leer." % (env["dialogIdObj"], env["dialogIdAttr"]), "PRESENTATION_DEFAULT", {}))
        else:
            if "automatisch" in (pres["dialogIdSource"] or ""):
                add(("INFO", "DIALOG_ID_DETECTED", "Dialog-ID %s gefunden in %s. Attributnamen in CFG.dialogIdAttr eintragen." % (pres["dialogId"], pres["dialogIdSource"]), None, {"source": pres["dialogIdSource"]}))
            dlg = _dialogs(ui, ctx).get(pres["dialogId"].upper())
            if dlg is None:
                add(("ERROR", "DIALOG_MISSING", "Dialog %s existiert nicht in der Praesentation %s (nach dem Upgrade verloren?)." % (pres["dialogId"], CFG["presentationApp"]), "PRESENTATION_DEFAULT", {"dialogId": pres["dialogId"]}))
            else:
                for t in _scanDialog(dlg):
                    add(t)
    elif not specs:
        add(("INFO", "NO_ATTRIBUTES", "Standardpraesentation ohne Spezifikationsattribute - Self Serve zeigt nur die Beschreibung.", None, {}))

    # 5) Beschreibung mit HTML
    if "DESCRIPTION_LONGDESCRIPTION" in env["offeringAttrs"]:
        ld = off.getString("DESCRIPTION_LONGDESCRIPTION") or ""
        if _find(u"<\\s*[a-zA-Z][^>]*>", ld):
            add(("INFO", "HTML_DESCRIPTION", "Langbeschreibung enthaelt HTML (wird ohne APAR DT451425 entfernt angezeigt).", None, {}))

    # 6) Skripte
    if withScripts:
        for t in _scanScripts(ui, ctx, itemnum):
            add(t)

    order = {"ERROR": 0, "WARNING": 1, "INFO": 2}
    F.sort(key=lambda f: order.get(f["severity"], 3))
    return {
        "itemnum": itemnum,
        "itemsetid": itemsetid,
        "description": off.getString("DESCRIPTION"),
        "status": status,
        "catalogs": catalogs,
        "presentation": pres,
        "attributes": specs,
        "findings": F,
        "fixable": sorted(set([f["fix"] for f in F if f["fix"] in FIXABLE])),
        "worksInSelfServe": not any([f["severity"] == "ERROR" for f in F]),
    }


def _offeringWhere(ui, env, p):
    obj = env["offeringObject"]
    if p.get("offering"):
        return _keyWhere(ui, obj, env["offeringAttrs"], p["offering"].upper(), (p.get("itemsetid") or "").upper() or None)
    st = (p.get("status") or CFG["defaultStatusFilter"]).upper()
    if st == "ALL" or "STATUS" not in env["offeringAttrs"]:
        return "1=1"
    return _sql(ui, "status=:1", [(obj, "STATUS", st)])


# -----------------------------------------------------------------------------
# Oeffentliche Funktion: analyze
#   params: offering, itemsetid, mode (analyze|inspect), status, maxresults, scripts
# -----------------------------------------------------------------------------
def analyze(ui, svc, paramsJson):
    try:
        p = fromJson(paramsJson or "{}")
        _LOG.info("CXSSOFFERLIB.analyze gestartet, Parameter: %s" % paramsJson)
        ctx = {}
        env = _env(ui, ctx)
        _LOG.info("CXSSOFFERLIB.analyze: Angebotsobjekt=%s, Notizen=%s" % (env["offeringObject"], env["notes"]))
        mode = (p.get("mode") or "analyze").lower()
        if mode not in ("analyze", "inspect"):
            return toJson({"ok": False, "error": "Unbekannter mode '%s'. Erlaubt: analyze, inspect." % mode,
                           "allowedParams": {"offering": "ITEMNUM, leer = alle",
                                             "itemsetid": "optional",
                                             "mode": "analyze | inspect",
                                             "status": "ACTIVE (Standard) | PENDING | ... | ALL",
                                             "maxresults": "Zahl, Standard 50",
                                             "scripts": "1 (Standard) | 0"}})
        if mode == "inspect":
            return toJson(_inspect(ui, ctx, env, p))

        maxr = int(p.get("maxresults") or CFG["defaultMaxResults"])
        withScripts = str(p.get("scripts", "1")) not in ("0", "false", "False")
        single = bool(p.get("offering"))
        s = None
        results, summary = [], {"analyzed": 0, "ok": 0, "broken": 0, "byCode": {}}
        try:
            s = _openSet(ui, env["offeringObject"], _offeringWhere(ui, env, p))
            s.setOrderBy("itemnum")
            m = s.moveFirst()
            while m is not None and summary["analyzed"] < maxr:
                r = _analyzeOne(ui, ctx, env, m, withScripts)
                summary["analyzed"] += 1
                if r["worksInSelfServe"]:
                    summary["ok"] += 1
                else:
                    summary["broken"] += 1
                for f in r["findings"]:
                    summary["byCode"][f["code"]] = summary["byCode"].get(f["code"], 0) + 1
                # Bei Massenanalyse nur Angebote mit Befund ausgeben
                if single or [f for f in r["findings"] if f["severity"] != "INFO"]:
                    if not single:
                        r.pop("attributes", None)
                    results.append(r)
                m = s.moveNext()
            summary["truncated"] = m is not None
        finally:
            _close(s)
        if single and not results:
            return toJson({"ok": False, "error": "Angebot %s nicht gefunden." % p.get("offering")})
        return toJson({"ok": True, "version": LIB_VERSION, "summary": summary,
                           "notes": env["notes"], "offerings": results})
    except (Throwable, Exception) as e:
        handleException(svc, e, False, "CXSSOFFERLIB.analyze")
        return toJson({"ok": False, "error": _msg(e)})


def _inspect(ui, ctx, env, p):
    """Liefert das aufgeloeste Datenmodell und Rohwerte eines Angebots - damit
    der Agent (oder du) die CFG-Kandidaten pruefen kann."""
    out = {"ok": True, "version": LIB_VERSION, "resolved": {
        k: env[k] for k in ("offeringObject", "extObject", "specObject", "catalogObject", "catalogLink",
                            "presTypeAttr", "presTypeObj", "dialogIdAttr", "dialogIdObj",
                            "specHidden", "specMandatory", "specDomain", "specValues")},
        "notes": env["notes"],
        "attributes": {
            "offering": sorted(env["offeringAttrs"].keys()),
            "ext": sorted(env["extAttrs"].keys()),
            "spec": sorted(env["specAttrs"].keys()),
        },
        "dialogsInPresentation": sorted(_dialogs(ui, ctx).keys())[:200]}
    if p.get("offering"):
        s = None
        try:
            s = _openSet(ui, env["offeringObject"], _offeringWhere(ui, env, p))
            m = s.moveFirst()
            if m is None:
                out["record"] = None
            else:
                out["record"] = dict([(a, m.getString(a)) for a in sorted(env["offeringAttrs"].keys())
                                      if not a.endswith("_LONGDESCRIPTION")])
                if env["extObject"]:
                    es = m.getMboSet("$CXSSEXT", env["extObject"], _keyWhere(ui, env["extObject"], env["extAttrs"], m.getString("ITEMNUM"),
                                     m.getString("ITEMSETID") if "ITEMSETID" in env["offeringAttrs"] else None))
                    em = es.moveFirst()
                    out["extRecord"] = dict([(a, em.getString(a)) for a in sorted(env["extAttrs"].keys())]) if em else None
        finally:
            _close(s)
    return out


# -----------------------------------------------------------------------------
# Oeffentliche Funktion: fix
#   params: offering (Pflicht), itemsetid, fixes ("ALL" | "HIDDEN_MANDATORY,PRESENTATION_DEFAULT"),
#           dryrun (Standard 1), statuscycle (Standard 0)
# -----------------------------------------------------------------------------
def fix(ui, svc, paramsJson):
    s = None
    try:
        p = fromJson(paramsJson or "{}")
        _LOG.info("CXSSOFFERLIB.fix gestartet, Parameter: %s" % paramsJson)
        if not p.get("offering"):
            return toJson({"ok": False, "error": "Parameter 'offering' ist Pflicht."})
        dryrun = str(p.get("dryrun", "1")) not in ("0", "false", "False")
        statuscycle = str(p.get("statuscycle", "0")) in ("1", "true", "True")
        req = p.get("fixes") or "ALL"
        if isinstance(req, basestring):
            req = [x.strip().upper() for x in req.split(",") if x.strip()]
        wanted = FIXABLE if "ALL" in req else [x for x in req if x in FIXABLE]
        unknownFixes = [x for x in req if x not in FIXABLE and x != "ALL"]

        ctx = {}
        env = _env(ui, ctx)
        s = _openSet(ui, env["offeringObject"], _offeringWhere(ui, env, p))
        off = s.moveFirst()
        if off is None:
            return toJson({"ok": False, "error": "Angebot %s nicht gefunden." % p["offering"]})

        before = _analyzeOne(ui, ctx, env, off, False)
        todo = [f for f in before["findings"] if f["fix"] in wanted]
        actions, problems = [], []
        if not todo:
            return toJson({"ok": True, "dryrun": dryrun, "message": "Nichts zu reparieren.",
                               "unknownFixes": unknownFixes, "before": before})

        statusDomain = env["offeringAttrs"].get("STATUS", {}).get("domainid")
        wasActive = (_toInternal(statusDomain, before["status"], off) or "").upper() == "ACTIVE"
        if wasActive and statuscycle and not dryrun:
            off.changeStatus(_toExternal(statusDomain, "PENDING", off, "PENDING"), Date(),
                             "CXSSOFFERFIX: Reparatur Self Serve", MboConstants.NOACCESSCHECK)
            s.save()
            s.reset()
            off = s.moveFirst()
            actions.append("Status ACTIVE -> PENDING")

        itemnum = before["itemnum"]
        itemsetid = before["itemsetid"]

        # HIDDEN_MANDATORY: Pflichtkennzeichen bei ausgeblendeten Attributen ohne Vorgabe entfernen
        hm = [f["data"]["assetattrid"] for f in todo if f["fix"] == "HIDDEN_MANDATORY"]
        if hm:
            ss = off.getMboSet("$CXSSSPECFIX", env["specObject"],
                               _keyWhere(ui, env["specObject"], env["specAttrs"], itemnum, itemsetid))
            m = ss.moveFirst()
            while m is not None:
                if m.getString("ASSETATTRID") in hm:
                    try:
                        m.setValue(env["specMandatory"], False, MboConstants.NOACCESSCHECK)
                        actions.append("%s.%s: %s = N" % (env["specObject"], m.getString("ASSETATTRID"), env["specMandatory"]))
                    except (Throwable, Exception) as e:
                        problems.append("Attribut %s: %s" % (m.getString("ASSETATTRID"), _msg(e)))
                m = ss.moveNext()

        # PRESENTATION_DEFAULT: auf Standardpraesentation zurueckstellen
        if [f for f in todo if f["fix"] == "PRESENTATION_DEFAULT"]:
            if not env["presTypeAttr"]:
                problems.append("Praesentationstyp-Attribut unbekannt - PRESENTATION_DEFAULT nicht moeglich.")
            else:
                if env["presTypeObj"] == env["offeringObject"]:
                    tgt, meta = off, env["offeringAttrs"][env["presTypeAttr"]]
                else:
                    es = off.getMboSet("$CXSSEXTFIX", env["extObject"],
                                       _keyWhere(ui, env["extObject"], env["extAttrs"], itemnum, itemsetid))
                    tgt, meta = es.moveFirst(), env["extAttrs"][env["presTypeAttr"]]
                if tgt is None:
                    problems.append("Kein Datensatz in %s - PRESENTATION_DEFAULT nicht moeglich." % env["presTypeObj"])
                else:
                    try:
                        if meta.get("maxtype") == "YORN":
                            tgt.setValue(env["presTypeAttr"], False, MboConstants.NOACCESSCHECK)
                            newVal = "N"
                        else:
                            newVal = _toExternal(meta.get("domainid"), "DEFAULT", tgt, "DEFAULT")
                            tgt.setValue(env["presTypeAttr"], newVal, MboConstants.NOACCESSCHECK)
                        actions.append("%s.%s: %s -> %s (Dialog-ID bleibt als Referenz erhalten)" % (
                            env["presTypeObj"], env["presTypeAttr"], before["presentation"]["type"], newVal))
                    except (Throwable, Exception) as e:
                        problems.append("Praesentation: %s" % _msg(e))

        if dryrun:
            s.rollback()
            result = {"ok": not problems, "dryrun": True, "plannedActions": actions, "problems": problems,
                      "hint": "Mit dryrun=0 ausfuehren. Ist das Angebot aktiv und die Aenderung wird abgelehnt, statuscycle=1 setzen."
                      if wasActive else "Mit dryrun=0 ausfuehren.",
                      "unknownFixes": unknownFixes, "before": before}
            return toJson(result)

        if problems:
            s.rollback()
            return toJson({"ok": False, "dryrun": False, "problems": problems,
                               "message": "Nichts gespeichert.", "before": before})
        s.save()

        if wasActive and statuscycle:
            s.reset()
            off = s.moveFirst()
            off.changeStatus(_toExternal(statusDomain, "ACTIVE", off, "ACTIVE"), Date(),
                             "CXSSOFFERFIX: Reparatur Self Serve", MboConstants.NOACCESSCHECK)
            s.save()
            actions.append("Status PENDING -> ACTIVE")

        s.reset()
        after = _analyzeOne(ui, {"_env": env}, env, s.moveFirst(), False)
        return toJson({"ok": True, "dryrun": False, "actions": actions, "unknownFixes": unknownFixes,
                           "before": {"findings": before["findings"]}, "after": after})
    except (Throwable, Exception) as e:
        try:
            if s is not None:
                s.rollback()
        except (Throwable, Exception):
            pass
        handleException(svc, e, False, "CXSSOFFERLIB.fix")
        return toJson({"ok": False, "error": _msg(e)})
    finally:
        _close(s)


# -----------------------------------------------------------------------------
# Einstieg ueber Kontext (service.invokeScript("CXSSOFFERLIB", ctx))
# Erwartet im Kontext: cxFunction ("analyze" | "fix"), cxParams (JSON-String),
# cxUserInfo, cxService. Schreibt das Ergebnis (JSON-String) nach cxResult.
# -----------------------------------------------------------------------------
if "cxFunction" in globals() and cxFunction:
    try:
        _fn = {"analyze": analyze, "fix": fix}.get(unicode(cxFunction))
        if _fn is None:
            cxResult = toJson({"ok": False, "error": "Unbekannte Funktion %s" % cxFunction})
        else:
            cxResult = _fn(cxUserInfo, cxService, cxParams)
        _LOG.info("CXSSOFFERLIB: %s fertig, %s Zeichen Ergebnis" % (cxFunction, len(cxResult or u"")))
    except (Throwable, Exception) as e:
        handleException(cxService, e, False, "CXSSOFFERLIB (Kontextaufruf)")
        cxResult = toJson({"ok": False, "error": _msg(e)})
