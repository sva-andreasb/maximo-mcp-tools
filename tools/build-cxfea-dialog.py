#!/usr/bin/env python3
"""Erzeugt den Self-Serve-Dialog CXFEASS aus dem Original-Dialog CXFEA (Original bleibt unveraendert).
Aenderungen (Begruendung: docs/self-serve-dialog-parser.md, Diagnose 2026-12-04):
 1. dataattribute auf die echten Spec-Slots: Self Serve bildet sie als 'PMSCCRSPEC.<slot>' ab, der Server liefert
    CXFEA_RECHNUMMER=alnvalue1, CXFEA_LEISTUNGSDATUM=datevalue1, CXFEA_GESAMTBRUTTO=alnvalue2 (Original: ALNVALUE1/2/3,
    das fuehrte zu unbeschrifteten Feldern und einem zweiten Datumsfeld 'Date').
    -> Leistungsdatum = DATEVALUE1. Gesamtbetrag (alnvalue2) und CXFEA_GERMANBRUTTO (alnvalue3) haben kein Feld, siehe unten.
 2. Positionstabelle (table/tablebody/tabledetails/buttongroup/pushbutton) entfernt: Self Serve rendert sie nicht.
    Die Positionen kommen aus der Self-Serve-Anpassung 7 (apps/SELFSERVE, Script CXFEAAPI).
 3. Button 'Berechnen' (mxevent CXCALC) und Feld 'Gesamtbetrag' entfernt: die Summe berechnet CXFEAAPI automatisch.
 4. <section label=...> -> statictext mit Fettschrift (Self Serve bricht sonst mit "reading 'label'" ab).
 5. Header-Section 'Link zum Angebot' (MAXPROPVALUE) samt datasrc entfernt (BMXAA4187E 'relationship NULL').
 6. Numerische IDs (und 7. Begruendung als multilinetextbox statt richtexteditor) bekommen das Praefix 'ss' (wie CXJumpSS).
Aufruf: python3 tools/build-cxfea-dialog.py [Ausgabedatei]"""
import re, sys
src = 'offers/CXFEA/original/artifacts/dialog-cxfea.xml'
out = sys.argv[1] if len(sys.argv) > 1 else 'offers/CXFEA/dialog-CXFEASS.xml'
x = open(src, encoding='utf-8').read()

x = x.replace('id="CXFEA" label="{0}"', 'id="CXFEASS" label="{0}"', 1)
assert 'id="CXFEASS"' in x

# 5. Link zum Angebot + MAXPROPVALUE-datasrc
x, k = re.subn(r'\s*<sectioncol id="1628601439290">.*?</sectioncol>', '', x, count=1, flags=re.S)
assert k == 1, k
x, k = re.subn(r'\s*<datasrc id="1628601439202"[^>]*/>', '', x, count=1)
assert k == 1, k

# 2. Positionstabelle
x, k = re.subn(r'\s*<sectionrow id="1628601881928">.*?</sectionrow>', '', x, count=1, flags=re.S)
assert k == 1, k
# 3. Berechnen-Button (sectioncol mit buttongroup); die Spalte mit dem Betrag bleibt
x, k = re.subn(r'\s*<sectioncol id="1628601961288">.*?</sectioncol>', '', x, count=1, flags=re.S)
assert k == 1, k

# 1. Slots
x, k = re.subn(r'<sctextbox dataattribute="ALNVALUE2" id="1628602139156" inputmode="required" label="Leistungsdatum" lookup="datelookup"/>',
               '<sctextbox dataattribute="DATEVALUE1" id="1628602139156" inputmode="required" label="Leistungsdatum" lookup="datelookup"/>', x)
assert k == 1, k
# Gesamtbetrag: kein Feld im Dialog. Die Summe berechnet CXFEAAPI und zeigt die Self-Serve-Anpassung 7 unter der Tabelle an
# (ein Feld wuerde der Client mit seinem veralteten Wert ueberschreiben).
# die Zeile enthaelt eine verschachtelte sectionrow: bis zum schliessenden Tag der aeusseren Zeile (naechste Zeile 1628601502372) entfernen
x, k = re.subn(r'\s*<sectionrow id="1628601884830">.*?</sectionrow>(?=\s*</section>\s*</sectioncol>\s*</sectionrow>\s*<sectionrow id="1628601502372">)', '', x, count=1, flags=re.S)
assert k == 1, k

# 7. Begruendung: richtexteditor wird von Self Serve nicht gerendert -> multilinetextbox (wie CXSWAntrag05SS)
x, k = re.subn(r'<richtexteditor dataattribute="PMSCREPORTEDDETAILS" datasrc="1628601439194" height="150" id="1628601805329"/>',
               '<multilinetextbox columns="65" dataattribute="PMSCREPORTEDDETAILS" datasrc="1628601439194" hidelabel="true" id="1628601805329" label="Begründung" rows="5"/>', x)
assert k == 1, k

# 4. Ueberschriften
n = [0]
def fix_section(m):
    tag = m.group(0)
    lab = re.search(r'\slabel="([^"]*)"', tag)
    if not lab: return tag
    tag2 = re.sub(r'\slabel="[^"]*"', '', tag)
    n[0] += 1
    text = lab.group(1).replace('\xa0', '').strip()
    add = '' if not text else '\n\t\t\t\t\t\t<statictext id="CXFEASS_h%d" label="&lt;b&gt;%s&lt;/b&gt;"/>' % (n[0], text)
    return tag2 + add
x = re.sub(r'<section\b[^>]*?>', fix_section, x)

# 6. numerische IDs
x = re.sub(r'(\b(?:id|datasrc|sigoptiondatasrc|parentdatasrc)=")(\d+)(")', r'\1ss\2\3', x)
import xml.dom.minidom
xml.dom.minidom.parseString(x.encode('utf-8'))  # wohlgeformt?
open(out, 'w', encoding='utf-8').write(x)
print('geschrieben:', out, '| Ueberschriften:', n[0])
