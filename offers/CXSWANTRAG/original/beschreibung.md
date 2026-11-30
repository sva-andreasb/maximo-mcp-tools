What we do

This is from a process view nothing special. We have a single offering
where the user can pick from a list of Software and request to use this.
This is routed into approval by manager, license management and if
applicable the license owner. If the license is granted we choose if
this is sent through an automation to Active Directory to grant
corresponding group memberships or this needs to be routed through a
manual process depending on settings maintained in License
(TLOAMLICENSE).

The software is chosen from the software catalog which we maintain
including pictures in application Software Catalog (TLOAMSOFTWARE).

The main problem with this is the lookup, showing the application
pictures to the user. There are additional fields that are shown based
on the users input, like if this needs to be installed on a special
computer or other things. I assume these fields will not be a problem
and will not rebuild them.

<img src="docx-media/media/image1.png"
style="width:6.29931in;height:3.40694in" />

<img src="docx-media/media/image2.png"
style="width:6.29931in;height:4.21042in" />

Rebuilding

For the software image we use the included function to add an image to a
record.

### Relations

We need a new relation IMGLIB from TLOAMSOFTWARE to IMGLIB:

| Parent        | Relationname | Child  | Where                                                          |
|---------------|--------------|--------|----------------------------------------------------------------|
| TLOAMSOFTWARE | IMGLIB       | IMGLIB | refobject = 'TLOAMSOFTWARE' and refobjectid = :tloamsoftwareid |

### Application TLOAMSWCTG

We need to edit application TLOAMSWCTG in order to be able to add
pictures to the entries. We need a new sigoption ITEMIMAGE to open the
dialog to add the image and a new section to show the image.

We need a new sigoption ITEMIMAGE with description „Add/Change Picture“
and need to add this to the action menu (OPTION, ITEMIMAGE, 10,1,MAIN).
Grant the right for this sigoption to (MAX)EVERYONE.

Add a new section to the main tab and add recordimage to it, set
height/width to 32pxx32px. This will also be the size we use in the
lookup.

<img src="docx-media/media/image3.png"
style="width:6.29167in;height:2.22917in" />

<img src="docx-media/media/image4.png"
style="width:5.42784in;height:3.9068in" />

<img src="docx-media/media/image5.png"
style="width:6.29167in;height:1.90625in" />

### Lookup

We need a new lookup in LOOKUPS.xml to select from that table and show
the image.

\<table id="cxswcatlookup4" inputmode="readonly" orderby="upper(swname)
asc" selectmode="single"\>

\<tablebody displayrowsperpage="10" filterable="true"
filterexpanded="true" id="cxswcatlookup4_tb"\>

\<tablecol filterable="false" hidden="false"
id="cxswcatlookup4_lookup_Table_tablebody_0_toggledetail" label="Info"
mxevent="toggledetailstate" mxevent_desc="Details anzeigen"
type="event"/\>

\<tablecol id="cxswcatlookup4_tb_tc3" label="Icon"\>

\<recordimage height="32" id="cxswcatlookup4_tb_ri1" thumbnail="true"
width="32"/\>

\</tablecol\>

\<tablecol cssclass="txtbold" dataattribute="swname"
id="cxswcatlookup4_tb_tc2" label="Software" mxevent="selectrecord"
mxevent_desc="Wechseln zu %1" sortable="true" type="link"/\>

\</tablebody\>

\<tabledetails id="cxswcatlookup4\_\_Table_Details"\>

\<section id="cxswcatlookup4_details_sect1" label="Software-Details"\>

\<sectionrow id="cxswcatlookup4_details_sect1_row1"\>

\<sectioncol id="cxswcatlookup4_details_sect1_row1_col1"\>

\<textbox dataattribute=" DESCRIPTION" id="cxswcatlookup4_tb_tc4"
label="Beschreibung" mxevent="selectrecord" mxevent_desc="Wechseln zu
%1" sortable="true" type="link"/\>

\</sectioncol\>

\</sectionrow\>

\</section\>

\</tabledetails\>

\</table\>

### Dialog

We need a dialog in PMSCOFFER for this offering, this is in the
directory as dialog-cxswantrag05.xml. Just add it to PMSCOFFER.

### Domain

We need a new tabledomain CXSWLOOKUP, looking to TLOAMSOFTWARE. Normally
we have some more advanced filters on this, here i just look if there
exists a picture for the software.

Domainid: CXSWLOOKUP  
Description: Lookup available software  
Object: TLOAMSOFTWARE  
Listen-Where: exists (select \* from imglib where
refobject='TLOAMSOFTWARE' and refobjectid =
tloamsoftware.tloamsoftwareid)

We also need an alndomain representing yes/no.

Domainid: CXYESNO  
Description: Yes/No  
Value1: Yes  
Value1 Desc: Yes  
Value2: No  
Value2 Desc: No

### Assetattributes

We need a few new assetattributes for the offering:

| Attribute          | Description             | Type  | Domain     |
|--------------------|-------------------------|-------|------------|
| CX_SWANTRAG_GAB    | Gültig ab               | ALN   |            |
| CX_SWANTRAG_GBIS   | Gültig bis              | ALN   |            |
| CX_SWANTRAG_ASSET  | PC-Name                 | ALN   |            |
| CX_SWANTRAG_SWNAME | Software / Berechtigung | TABLE | CXSWLOOKUP |
| CX_SWANTRAG_LOCAL  | Lokale Installation     | ALN   | CXYESNO    |

### Offering

Create a new offering CXSWANTRAG with description Software-Request. Give
it any classification and add it to a catalog.

Set to custom presentation and choose CXSWAntrag05. Add the
specifications in the following order:

- CX_SWANTRAG_GAB

- CX_SWANTRAG_GBIS

- CX_SWANTRAG_ASSET

- CX_SWANTRAG_SWNAME

- CX_SWANTRAG_LOCAL

For CX_SWANTRAG_SWNAME choose SWNAME as tableattribute. The lookup will
be provided in the dialog.

### Demodata

For demoing this you just need to add some pictures to elements in the
software catalog. I provided some in the folder „Software Images“. I
just added them to the first 4 entries i found.

### DM Package

I also created a migration package that includes: relation, application
TLOAMSWCTG, domains, assetattributes and the offering. Changes to
LOOKUP.xml and PMSCOFFER still need to be done manually. Also the
demodata settings need to be done manually.

## Using the offering

Open the offering in Self-Service-Center and choose a software from the
list. The list shows the software entries with the corresponding
pictures.

I show the original from our system in the video first, followed by the
rebuilt offering in our base system.
