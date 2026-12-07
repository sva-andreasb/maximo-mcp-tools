# Jython Script for SCCD
# Name: CXOFFFEA_SUBMIT
# Beschreibung: SubmitScript für Angebot CXFEA
# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)
# Version 1.6 (2026-12-07: Begruendung in Self Serve aus der Langbeschreibung)
#

from java.text import NumberFormat
from java.util import Locale
from com.ibm.tivoli.maximo.script import ScriptEngineContext

rc = 1
errmsg = ''
offeringAttributes = offeringAttributes #type: ignore
service = service #type: ignore
service.log("starting")

service.log("checking doclinks")
doclinksSet = offeringAttributes.getMboSet("SR.DOCLINKS")
if doclinksSet.isEmpty():
    rc =  0
    errmsg = u"Bitte hängen Sie die Rechnungsbelege unter \"Rechnungsbeleg anhängen\" an."
        
service.log("checking reason")
sr = offeringAttributes.getMboSet("SR").getMbo(0)
if sr and sr.isNull("DESCRIPTION_LONGDESCRIPTION"):
    rc = 0
    errmsg = u'Bitte geben Sie eine Begründung ein'

if rc == 1:
    service.log("generate description")
    text = []
    text.append(u"<b>Rechnungsnummer</b>: {}".format(offeringAttributes.getValue("CXFEA_RECHNUMMER")))
    text.append(u"<b>Leistungsdatum</b>: {}".format(offeringAttributes.getValue("CXFEA_LEISTUNGSDATUM")))
    text.append(u"")
    gFormat = NumberFormat.getNumberInstance(Locale.GERMAN)
    gFormat.setMinimumFractionDigits(2)
    gFormat.setMaximumFractionDigits(2)
    text.append(u"""<style type=\"text/css\">
    table.blueTable {
        text-align: left;
        font-size: medium !important;
    }
    table.blueTable td {
        border-left: 1px solid #AAAAAA;
        border-top: 1px solid #AAAAAA;
    }
    table.blueTable td:first-child {
        border-left: none;
    }
    table.blueTable thead {
        border-bottom: 2px solid #000000;
    }
    table.blueTable thead th {
        font-weight: bold;
        border-left: 1px solid #000000;
    }
    table.blueTable thead th:first-child {
        border-left: none;
    }

    table.blueTable tfoot td {
        font-size: 14px;
    }
    table.blueTable tfoot .links {
        text-align: right;
    }
    table.blueTable tfoot .links a{
        display: inline-block;
        background: #1C6EA4;
        color: #FFFFFF;
        padding: 2px 8px;
        border-radius: 5px;
    }
    </style>""")
    table = u"<table class=\"blueTable\"><thead><tr><th>Bezeichnung</th><th>Anzahl</th><th>Brutto-Preis</th><th>Summe</th></tr></thead><tbody>"
    detailSet = sr.getMboSet("CXEXPENSES")
    detailMbo = detailSet.moveFirst()
    while detailMbo:
        table += u"<tr><td>{}</td><td>{}</td><td style=\"text-align: right;\">{} €</td><td style=\"text-align: right;\">{} €</td></tr>".format(detailMbo.getString("DESCRIPTION"),detailMbo.getInt("AMOUNT"),gFormat.format(detailMbo.getDouble("PRICE")),gFormat.format(detailMbo.getInt("AMOUNT")*detailMbo.getDouble("PRICE")))
        detailMbo = detailSet.moveNext()
    table += u"</tbody></table>"
    text.append(table)
    text.append(u"")
    text.append(u"<b>Gesamtbetrag</b>: {} €".format(offeringAttributes.getValue("CXFEA_GESAMTBRUTTO")))
    text.append(u"")
    text.append(u"<b>Anhänge</b>:")
    doclinks = u"<ul>"
    doclinkMbo = doclinksSet.moveFirst()
    while doclinkMbo:
        doclinks += u"<li>{}</li>".format(doclinkMbo.getString("DOCINFO.DESCRIPTION"))
        doclinkMbo = doclinksSet.moveNext()
    doclinks += u"</ul>"
    text.append(doclinks)
    text.append(u"")
    # 2026-12-07: In Self Serve ist PMSCREPORTEDDETAILS (nicht persistent) hier leer, die Begruendung steht dann bereits
    # in der Langbeschreibung (die gleich ueberschrieben wird). Deshalb von dort uebernehmen.
    reason = sr.getString("PMSCREPORTEDDETAILS")
    if not reason:
        reason = sr.getString("DESCRIPTION_LONGDESCRIPTION")
    text.append(u"<b>Begründung</b>: {}".format(reason))
    sr.setValue("DESCRIPTION_LONGDESCRIPTION",u"<br />\n".join(text))

ScriptEngineContext.getCurrentContext().setProperty(ScriptEngineContext.OUTLOG, u"{}{}".format(rc,errmsg))
