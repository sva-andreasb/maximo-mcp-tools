#!/usr/bin/env python3
"""Baut die angepasste Self-Serve-app.xml aus apps/SELFSERVE/original/app.xml.
Aenderungen (CXSWANTRAG, Software-Lookup mit Bild):
 1. json-datasource cx_sw_img_ds auf der Seite offering
 2. Dialog cx_sw_img_lookup (Liste mit Bild, Software, Beschreibung)
 3. Bild der gewaehlten Software unter Lookup-Feldern (item.cxImage, gesetzt von AppCustomizations.js)
 4. Lizenzliste fuer den Reiter "Bereits zugeordnete Lizenzen" (cx_lic_ds, sichtbar wenn page.state.cxShowLic)
 5. CXLICOFF: Tabellen fuer die Reiter "Marked as Yes or unworked" / "Marked as No" mit Mehrfachauswahl,
    Ja/Nein je Zeile und den Buttons Mark as Yes / Mark as No / Save and refresh (sichtbar wenn page.state.cxLoTab)
 6. CXFEA: editierbare Positionsliste (AMOUNT, DESCRIPTION, PRICE, Zeile hinzufuegen/loeschen, Summe) unter den
    Angebotsfeldern, sichtbar wenn page.state.cxFeaOn (Angebot CXFEA, Daten: Script CXFEAAPI)
Die Logik steckt in apps/SELFSERVE/custom/AppCustomizations.js.
Aufruf: python3 tools/build-selfserve-custom.py"""
src = 'apps/SELFSERVE/original/app.xml'
out = 'apps/SELFSERVE/custom/app.xml'
x = open(src, encoding='utf-8').read()

def once(old, new):
    global x
    assert x.count(old) == 1, (x.count(old), old[:80])
    x = x.replace(old, new)

DS = '''<json-datasource id="cx_sw_img_ds" id-attribute="_id" src="{page.state.cxSwItems}" selection-mode="none" pre-load="false">
        <schema id="cxswsch">
          <attribute name="_id" unique-id="true" id="cxswa0"/>
          <attribute name="swname" searchable="true" title="Software" id="cxswa1"/>
          <attribute name="description" searchable="true" title="Beschreibung" id="cxswa2"/>
          <attribute name="image" id="cxswa3"/>
        </schema>
      </json-datasource>
      '''
once('<json-datasource id="dynamic_lookup_ds" ', DS + '<json-datasource id="dynamic_lookup_ds" ')

DLG = '''<dialog id="cx_sw_img_lookup" title="Software auswählen" size="lg" primary-action-text="Abbrechen" on-primary-action="cxCloseSoftwareLookup">
          <data-list id="cx_sw_img_list" datasource="cx_sw_img_ds" show-search="true" on-item-click="cxSelectSoftware" border="false" show-single-select-icon="false" tight="true">
            <list-item id="cxswli1">
              <box direction="row" padding-top="0.5" id="cxswbx1">
                <image src="{item.image}" height="32" width="32" title="{item.swname}" allow-popup="false" id="cxswim1"/>
                <box direction="column" padding-start="1" id="cxswbx2">
                  <label label="{item.swname}" theme="header-x-small" id="cxswlb1"/>
                  <label label="{item.description}" wrap="true" id="cxswlb2"/>
                </box>
              </box>
            </list-item>
          </data-list>
        </dialog>
        '''
once('<dialog id="cancelDialog" ', DLG + '<dialog id="cancelDialog" ')

IMG = '''</input-lookup-template>
                      <image src="{item.cxImage}" hidden="{!item.cxImage}" height="32" width="32" title="{item.value}" allow-popup="false" id="cxswimsel"/>'''
once('''on-click-arg="{item}" id="xmaer"/>
                      </input-lookup-template>''', '''on-click-arg="{item}" id="xmaer"/>
                      ''' + IMG)
LICDS = '''<json-datasource id="cx_lic_ds" id-attribute="_id" src="{page.state.cxLicItems}" selection-mode="none" pre-load="false">
        <schema id="cxlicsch">
          <attribute name="_id" unique-id="true" id="cxlica0"/>
          <attribute name="licensenum" title="Lizenz" id="cxlica1"/>
          <attribute name="description" title="Beschreibung" id="cxlica2"/>
        </schema>
      </json-datasource>
      '''
once('<json-datasource id="dynamic_lookup_ds" ', LICDS + '<json-datasource id="dynamic_lookup_ds" ')

LICBOX = '''<box hidden="{!page.state.cxShowLic}" direction="column" padding-top="1" padding-start="0.5" id="cxlicbox">
              <label label="{page.state.cxLicTitle}" theme="header-x-small" wrap="true" id="cxliclb"/>
              <data-list hidden="{!page.state.cxLicCount}" datasource="cx_lic_ds" border="false" show-search="false" show-single-select-icon="false" tight="true" id="cxliclist">
                <list-item id="cxlicli">
                  <box direction="column" id="cxlicrow">
                    <label label="{item.description}" theme="header-x-small" id="cxlicdesc"/>
                    <label label="{item.licensenum}" id="cxlicnum"/>
                  </box>
                </list-item>
              </data-list>
            </box>
            '''
once('<box border="false" id="bv2k3" ', LICBOX + '<box border="false" id="bv2k3" ')

LODS = ''
for t in ('yes', 'no'):
    LODS += """<json-datasource id="cx_lo_%(t)s_ds" id-attribute="_id" src="{page.state.cxLo_%(t)s}" selection-mode="multiple" pre-load="false">
        <schema id="cxlo%(t)ssch">
          <attribute name="_id" unique-id="true" id="cxlo%(t)sa0"/>
          <attribute name="description" searchable="true" title="Beschreibung" id="cxlo%(t)sa1"/>
          <attribute name="yes" id="cxlo%(t)sa2"/>
          <attribute name="no" id="cxlo%(t)sa3"/>
        </schema>
      </json-datasource>
      """ % {'t': t}
once('<json-datasource id="dynamic_lookup_ds" ', LODS + '<json-datasource id="dynamic_lookup_ds" ')

def lotable(t):
    T = t.upper()
    return """<table hidden="{page.state.cxLoTab != '%(T)s'}" datasource="cx_lo_%(t)s_ds" has-batch-action-toolbar="false" can-search="true" can-filter="false" can-sort="true" can-reorder-columns="false" has-column-config="false" rows-per-page="20" display-row-count="true" fill-parent="true" use-radio-button-single-select="false" id="cxlo%(t)stbl">
                <table-column name="description" label="Beschreibung" id="cxlo%(t)sc1">
                  <label label="{item.description}" wrap="true" id="cxlo%(t)sl1"/>
                </table-column>
                <table-column name="yes" label="Ja" width="90" id="cxlo%(t)sc2">
                  <button label="Ja" kind="{item.yes ? 'primary' : 'tertiary'}" on-click="cxLoSetRow" on-click-arg="{{'table': '%(T)s', 'id': item._id, 'field': 'YES', 'value': !item.yes}}" id="cxlo%(t)sb1"/>
                </table-column>
                <table-column name="no" label="Nein" width="90" id="cxlo%(t)sc3">
                  <button label="Nein" kind="{item.no ? 'primary' : 'tertiary'}" on-click="cxLoSetRow" on-click-arg="{{'table': '%(T)s', 'id': item._id, 'field': 'NO', 'value': !item.no}}" id="cxlo%(t)sb2"/>
                </table-column>
              </table>
              """ % {'t': t, 'T': T}

LOBOX = """<box hidden="{!page.state.cxLoTab}" direction="column" padding-top="1" padding-start="0.5" id="cxlobox">
              <label label="{page.state.cxLoInfo}" wrap="true" id="cxloinfo"/>
              <button-group align="start" id="cxlobg">
                <button label="Mark as Yes" kind="secondary" on-click="cxLoMark" on-click-arg="YES" disabled="{page.state.cxLoBusy}" id="cxlomy"/>
                <button label="Mark as No" kind="secondary" on-click="cxLoMark" on-click-arg="NO" disabled="{page.state.cxLoBusy}" id="cxlomn"/>
                <button label="Save and refresh" kind="primary" on-click="cxLoSave" disabled="{page.state.cxLoBusy}" id="cxlosv"/>
              </button-group>
              """ + lotable('yes') + lotable('no') + """</box>
            """
once('<box border="false" id="bv2k3" ', LOBOX + '<box border="false" id="bv2k3" ')

FEADS = """<json-datasource id="cx_fea_ds" id-attribute="_id" src="{page.state.cxFeaRows}" selection-mode="none" pre-load="false">
        <schema id="cxfeasch">
          <attribute name="_id" unique-id="true" id="cxfeaa0"/>
          <attribute name="description" id="cxfeaa1"/>
          <attribute name="amount" id="cxfeaa2"/>
          <attribute name="price" id="cxfeaa3"/>
          <attribute name="sum" id="cxfeaa4"/>
        </schema>
      </json-datasource>
      """
once('<json-datasource id="dynamic_lookup_ds" ', FEADS + '<json-datasource id="dynamic_lookup_ds" ')

def feafield(name, label, width, inner):
    return """<adaptive-column id="cxfeac_%s" small-width="100" medium-width="100" large-width="%d" xlarge-width="%d">
                      %s
                    </adaptive-column>
                    """ % (name, width, width, inner)

FEABOX = """<box hidden="{!page.state.cxFeaOn}" direction="column" padding-top="1" padding-start="0.5" id="cxfeabox">
              <label label="Positionen" theme="header-x-small" id="cxfeahd"/>
              <label label="{page.state.cxFeaInfo}" wrap="true" id="cxfeainfo"/>
              <repeat datasource="cx_fea_ds" id="cxfearep">
                <component slot="item" id="cxfeacmp">
                  <adaptive-row id="cxfeaar">
                    """ + feafield('desc', 'Beschreibung', 40, """<smart-input label="Beschreibung" value="{item.description}" on-change="cxFeaChange" on-change-arg="{{'id': item._id, 'field': 'description', 'evt': event}}" id="cxfeain1"/>""") \
                        + feafield('amount', 'Anzahl', 15, """<smart-input label="Anzahl" value="{item.amount}" on-change="cxFeaChange" on-change-arg="{{'id': item._id, 'field': 'amount', 'evt': event}}" id="cxfeain2"/>""") \
                        + feafield('price', 'Preis', 20, """<smart-input label="Brutto-Preis EUR" value="{item.price}" on-change="cxFeaChange" on-change-arg="{{'id': item._id, 'field': 'price', 'evt': event}}" id="cxfeain3"/>""") \
                        + feafield('sum', 'Summe', 15, """<smart-input label="Summe EUR" value="{item.sum}" readonly="true" id="cxfeain4"/>""") \
                        + feafield('del', 'Loeschen', 10, """<button label="Löschen" kind="tertiary" on-click="cxFeaDelete" on-click-arg="{item._id}" disabled="{page.state.cxFeaBusy}" id="cxfeadel"/>""") + """</adaptive-row>
                </component>
              </repeat>
              <button-group align="start" id="cxfeabg">
                <button label="Position hinzufügen" kind="secondary" on-click="cxFeaAdd" disabled="{page.state.cxFeaBusy}" id="cxfeaadd"/>
              </button-group>
              <label label="Gesamtbetrag EUR (brutto): {page.state.cxFeaTotal}" theme="header-x-small" id="cxfeatot"/>
            </box>
            """
once('<box border="false" id="bv2k3" ', FEABOX + '<box border="false" id="bv2k3" ')
# 8. Angebotsweise ausblenden (page.state.cxNoTable / cxNoAttach, gesetzt in AppCustomizations.js, CX_OFFER_UI)
once('''<box border="false" id="bv2k3" hidden="{!(page.state.selectedIndex == '-1')}"''', '''<box border="false" id="bv2k3" hidden="{!(page.state.selectedIndex == '-1') || page.state.cxNoTable}"''')
once('<box hidden="{page.state.isDescriptive}" id="n_amd">', '<box hidden="{page.state.isDescriptive || page.state.cxNoAttach}" id="n_amd">')
open(out, 'w', encoding='utf-8').write(x)
print('geschrieben:', out)
