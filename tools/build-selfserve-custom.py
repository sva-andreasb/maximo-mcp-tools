#!/usr/bin/env python3
"""Baut die angepasste Self-Serve-app.xml aus apps/SELFSERVE/original/app.xml.
Aenderungen (CXSWANTRAG, Software-Lookup mit Bild):
 1. json-datasource cx_sw_img_ds auf der Seite offering
 2. Dialog cx_sw_img_lookup (Liste mit Bild, Software, Beschreibung)
 3. Bild der gewaehlten Software unter Lookup-Feldern (item.cxImage, gesetzt von AppCustomizations.js)
 4. Lizenzliste fuer den Reiter "Bereits zugeordnete Lizenzen" (cx_lic_ds, sichtbar wenn page.state.cxShowLic)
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
open(out, 'w', encoding='utf-8').write(x)
print('geschrieben:', out)
