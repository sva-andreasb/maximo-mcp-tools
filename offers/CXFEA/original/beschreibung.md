# What we do

We have an offering where users can enter their refund and expenses
request. They have to enter the financial data, including the proofs
(receipt, check, etc) as attachment. Their manager checks and approves
it. A BIRT report gets generated and is extended by an automation script
with the attachments. This is sent to the financial system.

# How we implemented this

We have a dialog with some user-centric fields (name, phone, mail, IBAN
etc) that mostly gets automatically filled. After that a few financial
fields like invoice number and VAT-ID . Then there is a table where the
user can enter the single lines with amount, description and cost. The
user can click a button which calculates this all together and writes it
into a field. The request needs to have at least one attachment.

<img src="docx-media/media/image1.png"
style="width:6.3in;height:5.56875in" />

<img src="docx-media/media/image2.png"
style="width:6.3in;height:4.65764in" />

# Rebuilding

I will focus on the important mechanics, calculating the sum as well as
the attachment check.

## Tables and relationships

We need a new table CXEXPENSES where the request related data will be
stored. The table has a beanclass of
„com.ibm.ism.pmsc.custommbo.PmScComplexItemSet“ and these fields:

- TICKETID (sameas TICKET.TICKETID)

- Amount (Integer)

- Description (ALN 250)

- Price (Amount)

We also need a relation to this table:

| Object | Name       | Target     | Where                |
|--------|------------|------------|----------------------|
| SR     | CXEXPENSES | CXEXPENSES | Ticketid = :ticketid |

## Scripts

We need a AddToCart script which checks for doclinks and generates the
description.

\# Jython Script for SCCD

\# Name: CXOFFFEA_SUBMIT

\# Beschreibung: SubmitScript für Angebot CXFEA

\# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)

\# Version 1.5

\#

from java.text import NumberFormat

from java.util import Locale

from com.ibm.tivoli.maximo.script import ScriptEngineContext

rc = 1

errmsg = ''

offeringAttributes = offeringAttributes \#type: ignore

service = service \#type: ignore

service.log("starting")

service.log("checking doclinks")

doclinksSet = offeringAttributes.getMboSet("SR.DOCLINKS")

if doclinksSet.isEmpty():

rc = 0

errmsg = u"Bitte hängen Sie die Rechnungsbelege unter \\Rechnungsbeleg
anhängen\\ an."

service.log("checking reason")

sr = offeringAttributes.getMboSet("SR").getMbo(0)

if sr and sr.isNull("DESCRIPTION_LONGDESCRIPTION"):

rc = 0

errmsg = u'Bitte geben Sie eine Begründung ein'

if rc == 1:

service.log("generate description")

text = \[\]

text.append(u"\<b\>Rechnungsnummer\</b\>:
{}".format(offeringAttributes.getValue("CXFEA_RECHNUMMER")))

text.append(u"\<b\>Leistungsdatum\</b\>:
{}".format(offeringAttributes.getValue("CXFEA_LEISTUNGSDATUM")))

text.append(u"")

gFormat = NumberFormat.getNumberInstance(Locale.GERMAN)

gFormat.setMinimumFractionDigits(2)

gFormat.setMaximumFractionDigits(2)

text.append(u"""\<style type=\\text/css\\\>

table.blueTable {

text-align: left;

font-size: medium !important;

}

table.blueTable td {

border-left: 1px solid \#AAAAAA;

border-top: 1px solid \#AAAAAA;

}

table.blueTable td:first-child {

border-left: none;

}

table.blueTable thead {

border-bottom: 2px solid \#000000;

}

table.blueTable thead th {

font-weight: bold;

border-left: 1px solid \#000000;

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

background: \#1C6EA4;

color: \#FFFFFF;

padding: 2px 8px;

border-radius: 5px;

}

\</style\>""")

table = u"\<table
class=\\blueTable\\\>\<thead\>\<tr\>\<th\>Bezeichnung\</th\>\<th\>Anzahl\</th\>\<th\>Brutto-Preis\</th\>\<th\>Summe\</th\>\</tr\>\</thead\>\<tbody\>"

detailSet = sr.getMboSet("CXEXPENSES")

detailMbo = detailSet.moveFirst()

while detailMbo:

table += u"\<tr\>\<td\>{}\</td\>\<td\>{}\</td\>\<td style=\\text-align:
right;\\\>{} €\</td\>\<td style=\\text-align: right;\\\>{}
€\</td\>\</tr\>".format(detailMbo.getString("DESCRIPTION"),detailMbo.getInt("COUNT"),gFormat.format(detailMbo.getDouble("PRICE")),gFormat.format(detailMbo.getInt("COUNT")\*detailMbo.getDouble("PRICE")))

detailMbo = detailSet.moveNext()

table += u"\</tbody\>\</table\>"

text.append(table)

text.append(u"")

text.append(u"\<b\>Gesamtbetrag\</b\>: {}
€".format(offeringAttributes.getValue("CXFEA_GESAMTBRUTTO")))

text.append(u"")

text.append(u"\<b\>Anhänge\</b\>:")

doclinks = u"\<ul\>"

doclinkMbo = doclinksSet.moveFirst()

while doclinkMbo:

doclinks +=
u"\<li\>{}\</li\>".format(doclinkMbo.getString("DOCINFO.DESCRIPTION"))

doclinkMbo = doclinksSet.moveNext()

doclinks += u"\</ul\>"

text.append(doclinks)

text.append(u"")

text.append(u"\<b\>Begründung\</b\>:
{}".format(sr.getString("PMSCREPORTEDDETAILS")))

sr.setValue("DESCRIPTION_LONGDESCRIPTION",u"\<br /\>\n".join(text))

ScriptEngineContext.getCurrentContext().setProperty(ScriptEngineContext.OUTLOG,
u"{}{}".format(rc,errmsg))

We also need a script to calculate the sum. This needs an action
launchpoint CXCALC.

\# Jython Script for SCCD

\# Name: CXOFFFEA_CALCULATE

\# Beschreibung: Kalkuliert Summe für Angebot CXFEA

\# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)

\# Version 1.1

\#

from java.text import NumberFormat

from java.util import Locale

offeringAttributes = mbo \#type: ignore

sr = offeringAttributes.getMboSet("SR").getMbo(0)

numFormat =
NumberFormat.getNumberInstance(offeringAttributes.getUserInfo().getLocale())

numFormat.setMinimumFractionDigits(2)

numFormat.setMaximumFractionDigits(2)

calcSet = sr.getMboSet("CXEXPENSES")

sum = 0

calc = calcSet.moveFirst()

while calc:

if not calc.toBeDeleted():

sum = sum + (calc.getInt("COUNT") \* calc.getDouble("PRICE"))

calc = calcSet.moveNext()

offeringAttributes.setNewValue("CXFEA_GESAMTBRUTTO",numFormat.format(sum))

gFormat = NumberFormat.getNumberInstance(Locale.GERMAN)

gFormat.setMinimumFractionDigits(2)

gFormat.setMaximumFractionDigits(2)

offeringAttributes.setNewValue("CXFEA_GERMANBRUTTO",gFormat.format(sum))

## Dialog

We need this SigOption in PMSCOFFER and SRMSSCTR:

| Name   | Description        | Type                     |
|--------|--------------------|--------------------------|
| CXCALC | Calculate Expenses | Action invoked in the UI |

Grant Access for this to (MAX)EVERYONE in both apps.

Go to application designer and export PMSCOFFER. Edit the file and
insert dialog from dialog-cxfea.xml. Re-Import PMSCOFFER.xml

## Assetattributes

We need a few additional assetattributes:

| Attribute            | Description    | Type | Domain |
|----------------------|----------------|------|--------|
| CXFEA_RECHNUMMER     | Invoice number | ALN  |        |
| CXFEA_GESAMTBRUTTO   | Sum            | ALN  |        |
| CXFEA_GERMANBRUTTO   | Sum (German)   | ALN  |        |
| CXFEA_LEISTUNGSDATUM | Date           | ALN  |        |

## Offering

Create a new offering CXFEA. This will have the custom dialog CXFEA and
the following attributes:

- CXFEA_RECHNUMMER

- CXFEA_LEISTUNGSDATUM (Date)

- CXFEA_GESAMTBRUTTO

- CXFEA_GERMANBRUTTO (Hidden)

Set CXOFFFEA_SUBMIT as AddToCartScript.

DM Package

I created a DM package including object, relations, acripts,
assetattributes and offering.

# Using the offering

In the video i am showing our complete process first, followed by this
rebuilt process. Enter a receipt number and a date. Fill in the table
with the expenses and click on calculate after that. Fill in a reason
and attach at least 1 document. With no reason and no attachment you
will get an errormessage.
