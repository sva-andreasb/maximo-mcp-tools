#!/usr/bin/env python3
"""Erzeugt den Self-Serve-Dialog CXSWAntrag05SS aus dem Original (Original bleibt unveraendert).
Aenderungen (Begruendung: docs/self-serve-dialog-parser.md, Befund 2026-11-30 'reading label'):
 1. <section label=...> im ersten Reiter -> statictext mit Fettschrift (Self Serve bricht sonst mit
    "Cannot read properties of undefined (reading 'label')" ab).
 2. helpgrid -> statictext (helpgrid wird ignoriert).
 3. Hyperlink mit mxevent CXLAUNCH_ANFNEU -> statictext mit HTML-Link (CXJUMP-Muster). Ziel vorerst die Self-Serve-Suche
    nach 'Anforderung', bis das Zielangebot feststeht (ANF_URL unten anpassen).
 4. HTML im Label der Software-Auswahl entfernt.
 6. Numerische IDs bekommen das Praefix 'ss' (wie CXJumpSS).
 5. Header-Section "Link zum Angebot" (Webclient-Deeplink, statictext mit Parametern aus MAXPROPVALUE) und deren
    datasrc entfernt: Self Serve schickt sie als spi:statictexts mit 'null.propvalue' an CDUIDRAFTCR,
    Antwort BMXAA4187E 'relationship NULL does not exist for business object SR'.
 7. Tabelle PMSCAFFECTEDPERSON.TLOAMLICINTDIST im Reiter 'Bereits zugeordnete Lizenzen' entfernt: Self Serve macht daraus
    die leere Tabelle 'Add Building' und liest die Daten nicht. Die Liste zeigt jetzt die Self-Serve-Anpassung
    (apps/SELFSERVE, Script CXSWLICENSES).
Aufruf: python3 tools/build-cxswantrag-dialog.py [Ausgabedatei]"""
import re, sys
src = 'offers/CXSWANTRAG/original/artifacts/dialog-cxswantrag05.xml'
out = sys.argv[1] if len(sys.argv) > 1 else 'offers/CXSWANTRAG/dialog-CXSWAntrag05SS.xml'
x = open(src, encoding='utf-8').read()

x = x.replace('id="CXSWAntrag05" label="Softwareantrag"', 'id="CXSWAntrag05SS" label="Softwareantrag"', 1)
x = x.replace('id="CXSWAntrag05_', 'id="CXSWAntrag05SS_')
x = x.replace('CXSWAntrag05_properties', 'CXSWAntrag05SS_properties')

x = re.sub(r'\s*<sectioncol id="CXSWAntrag05SS_main_sc114">.*?</sectioncol>', '', x, count=1, flags=re.S)
x = re.sub(r'\s*<datasrc id="CXSWAntrag05SS_properties"[^>]*/>', '', x, count=1)
a = x.index('<tab '); b = x.index('<tab ', a + 5)
t = x[a:b]
n = [0]
# <section ... id="X" label="Y" ...>  (Attribute in beliebiger Reihenfolge)
def fix_section(m):
    tag = m.group(0)
    lab = re.search(r'\slabel="([^"]*)"', tag)
    if not lab: return tag
    tag2 = re.sub(r'\slabel="[^"]*"', '', tag)
    n[0] += 1
    text = lab.group(1).replace('\xa0', '').strip()
    add = '' if not text else '\n\t\t\t\t\t\t<statictext id="CXSWAntrag05SS_h%d" label="&lt;b&gt;%s&lt;/b&gt;"/>' % (n[0], text)
    return tag2 + add
t = re.sub(r'<section\b[^>]*?>', fix_section, t)

# helpgrid -> statictext
t = re.sub(r'<helpgrid id="([^"]+)" innerhtml="([^"]*)"/>', r'<statictext id="CXSWAntrag05SS_\1" label="\2"/>', t)
# Hyperlink mit Webclient-Event -> statictext mit HTML-Link (Self Serve rendert statictext als HTML)
ANF_URL = '/maximo/oslc/graphite/selfserve/index.html?_p=search&amp;value=Anforderung&amp;type=0#/search'
ANF = ('<statictext id="CXSWAntrag05SS_anflink" label="&lt;a href=&quot;%s&quot; target=&quot;_top&quot;&gt;'
       '&lt;b&gt;Link zum Antrag Anforderungsmanagement&lt;/b&gt;&lt;/a&gt;"/>' % ANF_URL)
t, k = re.subn(r'<hyperlink\b[^>]*mxevent="CXLAUNCH_ANFNEU"[^>]*/>', ANF, t)
assert k == 1, k
# HTML im Label des Software-Lookups
t = re.sub(r'(<textbox cssclass="bgyellow" dataattribute="TABLEVALUE1" hidelabel=")true(" id="1568197458034" label=")[^"]*(")',
           r'\1false\2Softwarekatalog IT\3', t)
x = x[:a] + t + x[b:]
# 6. Numerische IDs mit Praefix 'ss' (wie bei CXJumpSS), damit nichts mit dem Original-Dialog kollidiert.
x = re.sub(r'(\b(?:id|datasrc|sigoptiondatasrc|parentdatasrc)=")(\d+)(")', r'\1ss\2\3', x)
x, k = re.subn(r'\s*<table id="ss1566829137893"[^>]*relationship="PMSCAFFECTEDPERSON.TLOAMLICINTDIST">.*?</table>', '', x, flags=re.S)
assert k == 1, k
open(out, 'w', encoding='utf-8').write(x)
print('geschrieben:', out, '| Ueberschriften:', n[0])
