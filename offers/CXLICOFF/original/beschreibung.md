# What we do

We are legally obligated by the BSI IT-Grundschutz to check our license
allocations every year. Earlier this was handled via Excel. Every unit
leader got a manually created spreadsheet with all the allocated
licenses for their unit and had to say „yes“ or „no“ for every single
allocation. This was collected on a single point and merged again. You
can imagine that this was an extremely long and error-prone process.

We modernized this by shifting the license management to Maximo IT and
built some automations around the check. We have a set of custom tables
where we manage this yearly check and all statistics about it. In our
last check we had ~15k single allocations in 265 units checked in 6
weeks and were able to return ~5% of these license allocations.

<img src="docx-media/media/image1.png"
style="width:6.3in;height:7.42014in" />

When the check begins, every unit leader can open a specific offering
and is able to see all the license allocations for his unit. He/She can
say which license are still needed or which can be given back to the
pool. The unit leader is also able to say „i can not rate this, let the
specific person decide this“ (delegation). The allocations are shown in
a table where the unit leader can set a single line to yes/no or set all
marked entries to yes/no. The leader is also able to see which
allocations he already finished (and work again on them) and which he
has delegated. The leader can save his current state of work in order to
refresh the tables before sending the request. Some leaders (especially
in the IT) see a few hundred single allocations.

<img src="docx-media/media/image2.png"
style="width:6.3in;height:4.99236in" />

When the request is sent, all settings are evaluated by various
automatics and get actualized in the yearly license check as well as in
the current license inventory. For the user this is just an SR he never
really gets to see. We close this immediately after evaluation, but keep
it in order to be able to tell who answered what.

<img src="docx-media/media/image3.png"
style="width:6.29167in;height:6.01042in" />

# How we implemented this

This is just for your understanding, we dont need to rebuild the
complete process. I will later be focussing on the offering mechanics
only.

We have a table CXLICJLP as the main object for our license check. This
has two important related tables, CXLICJLP_REF for the units in the
current check and CXLICJLP_LICINTDIST for all license allocations in
this check. CXLICJLP_REF is either filled manually by our license
auditors or automatically when the auditors decide so.
CXLICJLP_LICINTDIST gets filled when our automatic (an escalation)
starts the check. It is a filtered copy of TLOAMLICINTDIST enriched with
some data we need to manage the check.

When the user opens the offering, the prepopulation-script reads from
CXLICJLP_LICINTDIST into SR.CXLICOFF_TODO (a), SR.CXLICOFF_DONE (b),
SR.CXLICOFF_DELE (c). These 3 tables are shown to the user where he can
see (a) all the allocations he still has to assess, (b) all the
allocations he already assessed and (c) all allocations he delegated to
the specific user.

When the user sends the offering the ADDTOCARTSCRIPT evaluates all the
choices he made. It gets written down to the longdescription of the
service request and is being updated in CXLICJLP_LICINTDIST. There
another script picks up the changes and makes the needed edits to
TLOAMLICINTDIST or creates a return request fort he allocation.

# Rebuilding

I am creating this on a fresh with demodata installed Maximo Manage
9.0.25. I try to focus only on the important parts to rebuild and not
the whole process. I skipped all work after the SR has been submitted so
we result in a service request with the description in status APPR and
updated data in CXLICDATA.

## Tables and Relationships

We need a new table CXLICDATA where we will be creating the to be copied
demodata. This will have these fields:

- Description (ALN 250)

- Yes (YORN)

- No (YORN)

- Personid (sameas PERSON.PERSONID)

We need 2 new tables: CXLICOFF_YES, CXLICOFF_NO. These will be the
tables shown in the offering. They have a beanclass of
„com.ibm.ism.pmsc.custommbo.PmScComplexItemSet“ and need 6 fields:

- Description (ALN 250)

- Yes (YORN)

- No (YORN)

- CXLICDATAID (sameas CXLICDATA.CXLICDATAID)

- Modified (YORN)

- TICKETID (sameas TICKET.TICKETID)

We need relationships to these tables:

| Object | Name         | Target       | Where                      |
|--------|--------------|--------------|----------------------------|
| SR     | CXLICOFF_YES | CXLICOFF_YES | Ticketid = :ticketid       |
| SR     | CXLICOFF_NO  | CXLICOFF_NO  | Ticketid = :ticketid       |
| SR     | CXLICDATA    | CXLICDATA    | Personid = :affectedperson |

If you want you can create a new List application for CXLICDATA in order
to manage/view the demodata.

## Scripts

Not every single design of these scripts may make sense. They are just
customized for the demo from our full process.

Prepopulation-Script:

\#CXLICOFFNEWSR

def add(addSet,addMbo,ticketid):

service.log('add')

td = addSet.addAtEnd()

td.setValue("TICKETID",ticketid)

td.setValue("CXLICDATAID",addMbo.getInt("CXLICDATAID"))

td.setValue("DESCRIPTION",addMbo.getString("DESCRIPTION"))

td.setValue("YES",addMbo.getBoolean("YES"),td.NOACTION)

td.setValue("NO",addMbo.getBoolean("NO"),td.NOACTION)

td.setValue("MODIFIED",False)

sr = offeringAttributes.getMboSet("SR").getMbo(0)

ticketid = sr.getString("TICKETID")

yesSet = sr.getMboSet("CXLICOFF_YES")

noSet = sr.getMboSet("CXLICOFF_NO")

service.log('got sets')

\# Take all Data belonging to the affectedperson and put it in one of
the two offering tables

dataSet = sr.getMboSet("CXLICDATA")

dataMbo = dataSet.moveFirst()

while dataMbo:

service.log('iterate')

if dataMbo.getBoolean("YES"):

add(yesSet,dataMbo,ticketid)

elif dataMbo.getBoolean("NO"):

add(noSet,dataMbo,ticketid)

else:

add(yesSet,dataMbo,ticketid)

dataMbo = dataSet.moveNext()

yesSet.save() \#needs to be saved so data validation in further scripts
work correctly

noSet.save()

AddToCartScript:

\#CXLICOFFSRCHANGES

from psdi.server import MXServer

mxServer = MXServer.getMXServer()

def check(workMbo):

global ld

if workMbo.isModified() or workMbo.getBoolean("MODIFIED"):

text = u'Set to Nothing'

if workMbo.getBoolean("YES"):

text = u'Set to Yes'

if workMbo.getBoolean("NO"):

text = u'Set to No'

updateData(workMbo)

ld.append(u"{} - {}".format(workMbo.getString("DESCRIPTION"),text))

def updateData(workMbo):

try:

dataSet = mxServer.getMboSet("CXLICDATA",workMbo.getUserInfo())

dataSet.setWhere("CXLICDATAID =
{}".format(workMbo.getInt("CXLICDATAID")))

dataSet.reset()

if dataSet.isEmpty():

raise Exception("data not found")

dataMbo = dataSet.moveFirst()

dataMbo.setValue("YES",workMbo.getBoolean("YES"))

dataMbo.setValue("NO",workMbo.getBoolean("NO"))

dataSet.save()

finally:

dataSet.cleanup()

ld = \[\]

sr = offeringAttributes.getMboSet("SR").getMbo(0)

yesSet = sr.getMboSet("CXLICOFF_YES")

yesMbo = yesSet.moveFirst()

ld.append(u"\<b\>From Yes Table\</b\>:")

while yesMbo:

check(yesMbo)

yesMbo = yesSet.moveNext()

noSet = sr.getMboSet("CXLICOFF_NO")

noMbo = noSet.moveFirst()

ld.append(u"")

ld.append(u"\<b\>From No Table\</b\>:")

while noMbo:

check(noMbo)

noMbo = noSet.moveNext()

sr.setValue("DESCRIPTION_LONGDESCRIPTION",u"{}".format(u'\<br
/\>\n'.join(ld)))

We need a script that the button switches. If i click on „Yes“ for a row
i want that „No“ gets disabled and vice versa. This needs four attribute
launchpoints, all attribute onAction for CXLICOFF_YES.YES = CLYYES,
CXLICOFF_YES.NO = CLYNO, CXLICOFF_NO.YES = CLNYES, CXLICOFF_NO.NO =
CLNNO

\#CXLICOFFBUTTONCHECK

def buttonYes():

if mbo.getBoolean("YES"):

mbo.setValue("NO",False)

def buttonNo():

if mbo.getBoolean("NO"):

mbo.setValue("YES",False)

if launchPoint in ('CLYYES','CLNYES'):

buttonYes()

elif launchPoint in ('CLYNO','CLNNO'):

buttonNo()

We also need a script that the user can trigger on a button, so that all
marked rows get set. This is running from four action launchpoints,
CXLICOFFYYES, CXLICOFFYNO, CXLICOFFNYES, CXLICOFFNNO

\#CXLICSRUPDATESEL

def updateSelection(relation,field,value=True,unselect=True):

if relation is None or field is None:

raise Exception("erraneous call")

\# Get Selected Licenses

selSet = mbo.getMboSet(relation)

selected = selSet.getSelection()

selectedIt = selected.iterator()

while selectedIt.hasNext():

curLic = selectedIt.next()

curLic.setValue(field,value)

if unselect:

selSet.unselectAll()

if launchPoint == "CXLICOFFYYES":

updateSelection("SR.CXLICOFF_YES","YES")

if launchPoint == "CXLICOFFYNO":

updateSelection("SR.CXLICOFF_YES","NO")

if launchPoint == "CXLICOFFNYES":

updateSelection("SR.CXLICOFF_NO","YES")

if launchPoint == "CXLICOFFNNO":

updateSelection("SR.CXLICOFF_NO","NO")

And finally we need a script the user can use to save the current state.
This uses only one action launchpoint CXLICOFFSAVE

\#CXLICSRSAVE

def moveData(targetSet,source):

if not targetSet or not source:

raise Exception("Missing MboSet")

add = targetSet.addAtEnd()

add.setValue("TICKETID",source.getString("TICKETID"))

add.setValue("DESCRIPTION",source.getString("DESCRIPTION"))

add.setValue("CXLICDATAID",source.getInt("CXLICDATAID"))

add.setValue("YES",source.getBoolean("YES"),add.NOACTION)

add.setValue("NO",source.getBoolean("NO"),add.NOACTION)

add.setValue("MODIFIED",True)

sr = mbo.getMboSet("SR").getMbo(0) \#mbo -\> offeringAttributes

yesSet = sr.getMboSet("CXLICOFF_YES")

noSet = sr.getMboSet("CXLICOFF_NO")

yesMbo = yesSet.moveFirst()

while yesMbo:

service.log(u"on yesMbo with ID {} - Yes {} - No {} - Modified {} -
tobeAdded
{}".format(yesMbo.getInt("CXLICDATAID"),yesMbo.getBoolean("YES"),yesMbo.getBoolean("NO"),yesMbo.isModified(),yesMbo.toBeAdded()))

if yesMbo.isModified() and not yesMbo.toBeAdded():

yesMbo.setValue("MODIFIED",True)

if yesMbo.getBoolean("NO"):

moveData(noSet,yesMbo)

yesMbo.delete()

yesMbo = yesSet.moveNext()

noMbo = noSet.moveFirst()

while noMbo:

service.log(u"on noMbo with ID {} - Yes {} - No {} - Modified {} -
tobeAdded
{}".format(noMbo.getInt("CXLICDATAID"),noMbo.getBoolean("YES"),noMbo.getBoolean("NO"),noMbo.isModified(),noMbo.toBeAdded()))

if noMbo.isModified() and not noMbo.toBeAdded():

noMbo.setValue("MODIFIED",True)

if noMbo.getBoolean("YES"):

moveData(yesSet,noMbo)

noMbo.delete()

noMbo = noSet.moveNext()

yesSet.save()

noSet.save()

mbo.getThisMboSet().save()

## Dialog

We need the following SigOptions in PMSCOFFER and SRMSSCTR:

| Name         | Description                                  | Type                     |
|--------------|----------------------------------------------|--------------------------|
| CXLICOFFYYES | Mark selected Yes in Table CXLICOFF_YES      | Action invoked in the UI |
| CXLICOFFYNO  | Mark selected No in Table CXLICOFF_YES       | Action invoked in the UI |
| CXLICOFFNYES | Mark selected Yes in Table CXLICOFF_NO       | Action invoked in the UI |
| CXLICOFFNNO  | Mark selected No in Table CXLICOFF_NO        | Action invoked in the UI |
| CXLICOFFSAVE | Save the current state for offering CXLICOFF | Action invoked in the UI |

Grant Access for those to (MAX)EVERYONE in both apps.

Go to application designer and export PMSCOFFER. Edit the file and
insert the following dialog. Re-Import PMSCOFFER.xml

\<dialog
beanclass="com.ibm.ism.pmsc.webclient.beans.shoppingcr.PmScInputSpecBean"
headercss="pmscoffcat_dialog_header" id="cxlicoff" label="{0}"
labelcss="pmscoffcat_dialog_header" relationship="PMSCCRSPEC"\>

\<datasrc id="1779350791917" relationship="PMSCOFFERING"/\>

\<datasrc
beanclass="com.ibm.ism.pmsc.webclient.beans.shoppingcr.PmScExtendedTooltipBean"
id="1779350791925" relationship="SR"/\>

\<datasrc id="1779350791929" relationship="SR"/\>

\<paramvalues id="1779350791934" property="label"\>

\<paramvalue dataattribute="DESCRIPTION" datasrc="1779350791917"
id="1779350791938" position="0"/\>

\</paramvalues\>

\<section id="1779350791942" textcss="pmscoffcat_text_node"\>

\<sectioncol id="1779350791947" width="10%"\>

\<section id="1779350791951"\>

\<recordimage datasrc="1779350791917" id="1779350791956"
thumbnail="true"/\>

\</section\>

\</sectioncol\>

\<sectioncol id="1779350791960" width="90%"\>

\<section cssclass="pmscoffcat_text_node" id="1779350791964"
labellayout="horizontal"\>

\<sectioncol id="1779350791967" width="20%"\>

\<section cssclass="pmscoffcat_text_node" id="1779350791970"
labelalign="left" labellayout="horizontal"\>

\<textbox align="left" dataattribute="itemnum" datasrc="1779350791917"
id="1779350791973" inputmode="READONLY" label="Artikel"
labelcss="pmscoffcat_text_node"
textcss="pmscoffcat_text_node_offering_itemnum"/\>

\<textbox align="left" dataattribute="statusdate"
datasrc="1779350791917" id="1779350791977" inputmode="READONLY"
label="Letzte Aktualisierung" labelcss="pmscoffcat_text_node"
textcss="pmscoffcat_text_node_noborder"/\>

\</section\>

\</sectioncol\>

\<sectioncol id="1779350791980" width="20%"\>

\<section cssclass="pmscoffcat_text_node" id="1779350791984"
labelalign="left" labellayout="horizontal"
sigoption="PMSCOFFERINGFEEDBACK" sigoptiondatasrc="1779350791917"\>

\<statictext align="left" id="1779350791988" label="Kommentare:
&lt;b&gt;{0}&lt;/b&gt;"\>

\<paramvalues id="1779350791992" property="label"\>

\<paramvalue dataattribute="commentcount" datasrc="1779350791917"
id="1779350791996" position="0"/\>

\</paramvalues\>

\</statictext\>

\<image align="left" cssclass="pmscoffcat_text_node_img"
dataattribute="avgranking" datasrc="1779350791917" height="22"
id="1779350792002" imagename="blank.gif" label="Bewertung"
sigoption="PMSCOFFERRANKINGSTAR" sigoptiondatasrc="1779350791917"
width="63"/\>

\</section\>

\</sectioncol\>

\<sectioncol id="1779350792006" width="50%"\>

\<statictext align="left" datasrc="1779350791917" id="1779350792010"
label="Abwicklungszeit: &lt;b&gt;{0} {1}&lt;/b&gt;"
sigoption="PMSCSHOWFFIL"\>

\<paramvalues id="1779350792015" property="label"\>

\<paramvalue dataattribute="fulfilltime" datasrc="1779350791917"
id="1779350792019" position="0"/\>

\<paramvalue dataattribute="fulfilluom" datasrc="1779350791917"
id="1779350792023" position="1"/\>

\</paramvalues\>

\</statictext\>

\<hyperlink align="left" datasrc="1779350791917" id="1779350792028"
image="menu_icon_viewattachments.gif"
imagecss="pmscoffcat_text_node_hyperlink" label="Angebotsdokumente"
mxevent="pmscsh_viewattachments" sigoption="SHOWATTACH"
textcss="pmscoffcat_text_node_hyperlink_label"/\>

\</sectioncol\>

\</section\>

\<section id="1779350792032" textcss="pmscoffcat_text_node"\>

\<sectionrow id="1779350792035"\>

\<richtextviewer dataattribute="DESCRIPTION_LONGDESCRIPTION"
datasrc="1779350791917" hidelabel="true" id="1779350792038"
label="Beschreibung" textcss="pmscoffcat_textarea_node" width="750"/\>

\</sectionrow\>

\</section\>

\</sectioncol\>

\</section\>

\<tabgroup id="1779350792041"\>

\<tab id="1779350792044" label="Details des Angebots"
labelcss="pmscoffcat_tablabel" textcss="pmscoffcat_text_node"\>

\<section id="cxlicoff_s1"\>

\<tabgroup id="cxlicoff_tg1"\>

\<tab id="cxlicoff_tg1_tab1" label="Marked as Yes or unworked"
labelcss="pmscoffcat_tablabel" textcss="pmscoffcat_text_node"\>

\<section datasrc="1779350791929" id="cxlicoff_tab1_s1"\>

\<sectionrow id="cxlicoff_tab1_s1r1"\>

\<sectioncol id="cxlicoff_tab1_s1r1c1"\>

\<buttongroup align="left" datasrc="cxlicoff" id="cxlicoff_tab1_bg1"\>

\<srmpushbutton id="cxlicoff_tab1_bg1_pb1" label="Mark as Yes"
mxevent="CXLICOFFYYES"/\>

\<srmpushbutton id="cxlicoff_tab1_bg1_pb2" label="Mark as No"
mxevent="CXLICOFFYNO"/\>

\<srmpushbutton id="cxlicoff_tab1_bg1_pb3" label="Save and refresh"
mxevent="CXLICOFFSAVE"/\>

\</buttongroup\>

\</sectioncol\>

\</sectionrow\>

\<sectionrow id="cxlicoff_tab1_s1r2"\>

\<sectioncol id="cxlicoff_tab1_s1r2c1"\>

\<table id="cxlicoff_tab1_tbl1" label="Marked as Yes / Unworked"
relationship="CXLICOFF_YES" selectmode="multiple"\>

\<tablebody displayrowsperpage="5" id="cxlicoff_tab1_tbl1_tb"\>

\<tablecol dataattribute="CXLICOFF_YESID" filterable="false"
id="cxlicoff_tab1_tbl1_tc1" mxevent="toggleselectrow" sortable="false"
type="event"/\>

\<tablecol dataattribute="DESCRIPTION" id="cxlicoff_tab1_tbl1_tc2"
inputmode="readonly"/\>

\<tablecol dataattribute="YES" id="cxlicoff_tab1_tbl1_tc3"/\>

\<tablecol dataattribute="NO" id="cxlicoff_tab1_tbl1_tc4"/\>

\</tablebody\>

\</table\>

\</sectioncol\>

\</sectionrow\>

\</section\>

\</tab\>

\<tab id="cxlicoff_tg1_tab2" label="Marked as No"
labelcss="pmscoffcat_tablabel" textcss="pmscoffcat_text_node"\>

\<section datasrc="1779350791929" id="cxlicoff_tab2_s1"\>

\<sectionrow id="cxlicoff_tab2_s1r1"\>

\<sectioncol id="cxlicoff_tab2_s1r1c1"\>

\<buttongroup align="left" datasrc="cxlicoff" id="cxlicoff_tab2_bg1"\>

\<srmpushbutton id="cxlicoff_tab2_bg1_pb1" label="Mark as Yes"
mxevent="CXLICOFFNYES"/\>

\<srmpushbutton id="cxlicoff_tab2_bg1_pb2" label="Mark as No"
mxevent="CXLICOFFNNO"/\>

\<srmpushbutton id="cxlicoff_tab2_bg1_pb3" label="Save and refresh"
mxevent="CXLICOFFSAVE"/\>

\</buttongroup\>

\</sectioncol\>

\</sectionrow\>

\<sectionrow id="cxlicoff_tab2_s1r2"\>

\<sectioncol id="cxlicoff_tab2_s1r2c1"\>

\<table id="cxlicoff_tab2_tbl1" label="Marked as Yes / Unworked"
relationship="CXLICOFF_NO" selectmode="multiple"\>

\<tablebody displayrowsperpage="5" id="cxlicoff_tab2_tbl1_tb"\>

\<tablecol dataattribute="CXLICOFF_NOID" filterable="false"
id="cxlicoff_tab2_tbl1_tc1" mxevent="toggleselectrow" sortable="false"
type="event"/\>

\<tablecol dataattribute="DESCRIPTION" id="cxlicoff_tab2_tbl1_tc2"
inputmode="readonly"/\>

\<tablecol dataattribute="YES" id="cxlicoff_tab2_tbl1_tc3"/\>

\<tablecol dataattribute="NO" id="cxlicoff_tab2_tbl1_tc4"/\>

\</tablebody\>

\</table\>

\</sectioncol\>

\</sectionrow\>

\</section\>

\</tab\>

\</tabgroup\>

\</section\>

\</tab\>

\<tab id="1779350792126" label="Weitere Details"
labelcss="pmscoffcat_tablabel" sigoption="PMSCSHOWINFO"
sigoptiondatasrc="1779350791917" textcss="pmscoffcat_text_node"\>

\<richtexteditor dataattribute="moreinfo_longdescription"
datasrc="1779350791917" extra_plugins="\[\]" height="200"
id="1779350792130" inputmode="readonly" label="Weitere Details"
plugins="\[\]" textcss="pmscoffcat_textarea_node" width="850"/\>

\</tab\>

\<tab id="1779350792133" label="Kommentare und Bewertungen"
labelcss="pmscoffcat_tablabel" sigoption="PMSCOFFERINGFEEDBACK"
sigoptiondatasrc="1779350791917" textcss="pmscoffcat_text_node"\>

\<table id="1779350792138" inputmode="readonly" label="Kommentare und
Bewertungen" orderby="userranking desc" parentdatasrc="1779350791917"
relationship="PMSCOFFERINGSURVEYACTIVE"\>

\<tablebody displayrowsperpage="5" id="1779350792142"\>

\<tablecol dataattribute="userranking" id="1779350792146"
label="Bewertung" sortable="true"\>

\<image align="left" height="22" id="1779350792150"
imagename="blank.gif" sigoption="PMSCOFFERUCRSTAR" width="63"/\>

\</tablecol\>

\<tablecol dataattribute="ratedate" id="1779350792154" label="Datum des
Kommentars" sortable="true"/\>

\<tablecol dataattribute="userid" id="1779350792156" label="Benutzer"
sortable="true"/\>

\<tablecol dataattribute="usercomments" id="1779350792159"
label="Benutzerkommentare" sortable="false"/\>

\</tablebody\>

\</table\>

\</tab\>

\</tabgroup\>

\<section datasrc="1779350791917" id="1779350792162"
textcss="pmscoffcat_text_node"\>

\<buttongroup id="1779350792164" textcss="pmscoffcat_text_node"\>

\<srmpushbutton id="1779350792167" label="Zu Favoriten hinzufügen"
mxevent="addtofav" sigoption="HIDEFAVORITE"/\>

\<srmpushbutton id="1779350792169" label="Aus Favoriten löschen"
mxevent="deletefav" sigoption="HIDEDELETEFAV"/\>

\<srmpushbutton id="1779350792172" label="Angebot bewerten"
mxevent="rateoffering" sigoption="PMSCOFFERINGFEEDBACK"/\>

\<srmpushbutton id="1779350792174" label="Abbrechen" mxevent="dialogok"
value="cancelClicked"/\>

\<srmpushbutton align="right" id="1779350792122" label="Request
übergeben" mxevent="shippingInfo" sigoption="SHOWSDSUBMIT"
textcss="pmscoffcat_offering_button"/\>

\</buttongroup\>

\</section\>

\</dialog\>

\<dialog
beanclass="com.ibm.ism.pmsc.webclient.beans.offering.OfferingChangeStatusBean"
id="list_itemstatus" label="Status ändern" parentdatasrc="MAINRECORD"
relationship="ITEMCHANGESTATUS" savemode="ONUNLOAD"\>

\<section id="list_changeitemstatus_grid1"\>

\<sectionrow id="list_changeitemstatus_grid1_1"\>

\<sectioncol id="list_changeitemstatus_grid1_1_1"\>

\<section id="list_changeitemstatus_grid1_1_1_grid4"\>

\<combobox dataattribute="status"
id="list_changeitemstatus_grid1_1_1_grid4_1"/\>

\<checkbox dataattribute="rolldown"
id="list_changeitemstatus_grid1_1_1_grid4_2" label="Neuen Status auf
Organisationen anwenden"/\>

\<textbox dataattribute="Memo"
id="list_changeitemstatus_grid1_1_1_grid4_3"/\>

\</section\>

\</sectioncol\>

\</sectionrow\>

\</section\>

\<buttongroup id="list_changeitemstatus_2"\>

\<pushbutton default="true" id="list_changeitemstatus_2_1" label="OK"
mxevent="dialogok"/\>

\<pushbutton id="list_changeitemstatus_2_2" label="Abbrechen"
mxevent="dialogcancel"/\>

\</buttongroup\>

\</dialog\>

## Catalog

Create a new offering Catalog „STANDARD“ and associate it to
(MAX)EVERYONE.

ITEMNUM – STANDARD  
DESCRIPTION – Default Catalog  
STATUS – ACTIVE

Grant Access for this catalog to (MAX)EVERYONE. Create Restrictions for
Offering Catalog and Self-Service-Center.

## Offering

Create a new offering CXLICOFF. This will not need any attributes but
will have a custom dialog and some scripts. Use CXLICOFFNEWSR as
Prepopulationscript and CXLICOFFSRCHANGES as AddToCartScript. Select
custom dialog „cxlicoff“ as dialog. Assign the offering to a catalog and
activate it

ITEMNUM – CXLICOFF  
DESCRIPTION – LicOff Demo  
Classification – any, i choosed IEMSWD  
PREPOPULATIONSCRIPT – CXLICOFFNEWSR  
ADDTOCARTSCRIPT – CXLICOFFSRCHANGES  
PRESENTATIONTYPE – Custom  
PRESENTATIONXML - cxlicoff

## DemoData

We need some Demodata in CXLICDATA. This creates 6 entries for MAXADMIN
and 6 entries for WILSON:

INSERT INTO CXLICDATA (CXLICDATAID, DESCRIPTION, YES, NO, PERSONID)
VALUES

(nextval for CXLICDATAIDSEQ, 'Demo Entry 1', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Demo Entry 2', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Demo Entry 3', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Demo Entry 4', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Demo Entry 5', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Demo Entry 6', 0, 0, 'MAXADMIN'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 1', 0, 0, 'WILSON'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 2', 0, 0, 'WILSON'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 3', 0, 0, 'WILSON'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 4', 0, 0, 'WILSON'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 5', 0, 0, 'WILSON'),

(nextval for CXLICDATAIDSEQ, 'Wilson Entry 6', 0, 0, 'WILSON');

# Using the offering

With the given demodata, you can open this offering as WILSON or as
MAXADMIN. You are presented the list of entries you still have to work
on in tab „Marked as Yes or unworked“.

<img src="docx-media/media/image4.png"
style="width:6.3in;height:3.68958in" />

You can click on yes or no for every single line. If you have already
clicked yes in a single line and then click no, the yes should be
disabled again (and vice versa).

<img src="docx-media/media/image5.png"
style="width:6.3in;height:0.39097in" />

<img src="docx-media/media/image6.png"
style="width:6.3in;height:0.33472in" />

Alternatively you can mark the rows in front of the line and click the
buttons for „Mark as Yes“ or „Mark as No“ and all marked rows will get
set to yes or no.

<img src="docx-media/media/image7.png"
style="width:6.3in;height:3.58472in" />

<img src="docx-media/media/image8.png"
style="width:6.3in;height:3.72431in" />

If you click on „Save and Refresh“, all entries marked with no will be
moved to the second table.

<img src="docx-media/media/image9.png"
style="width:6.3in;height:3.72847in" />

<img src="docx-media/media/image10.png"
style="width:6.3in;height:3.56042in" />

<img src="docx-media/media/image11.png"
style="width:6.3in;height:2.72292in" />

When you send the request (Request übergeben), a service request will be
created listing all the changes you made.

<img src="docx-media/media/image12.png"
style="width:3.64634in;height:2.16697in" />

<img src="docx-media/media/image13.png"
style="width:6.3in;height:2.00139in" />

<img src="docx-media/media/image14.png"
style="width:6.3in;height:1.23819in" />
