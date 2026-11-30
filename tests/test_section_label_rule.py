#!/usr/bin/env python3
"""Logiktest der Regel SECTION_LABEL_FIRST_TAB aus scripts/autoscripts/CXSSOFFERLIB.py (_scanDialog/_inFirstTab).

Es gibt kein lokales Jython. Die Regel wird hier mit xml.dom.minidom nachgebildet und gegen den
PMSCOFFER-Export geprueft. Der Lauf der echten Bibliothek gegen das Livesystem bleibt ein eigener Test
(script_cxssofferanalyze, siehe docs/stand-und-naechste-schritte.md).

Aufruf: python3 tests/test_section_label_rule.py [export.xml]
"""
import os
import sys
import unittest
from xml.dom import minidom

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_EXPORT = os.path.join(HERE, "..", "apps", "PMSCOFFER", "PMSCOFFER-2026-11-30-nach-import-check.xml")


def in_first_tab(n):
    p = n.parentNode
    while p is not None and p.nodeType == 1:
        if p.tagName.lower() == "tab":
            tg = p.parentNode
            if tg is None or tg.nodeType != 1:
                return False
            for k in tg.childNodes:
                if k.nodeType == 1 and k.tagName.lower() == "tab":
                    return k.isSameNode(p)
            return False
        p = p.parentNode
    return False


def labeled_sections(dialog):
    return [s.getAttribute("id") for s in dialog.getElementsByTagName("section")
            if s.getAttribute("label") and in_first_tab(s)]


def rule_fires(dialog):
    return len(labeled_sections(dialog)) > 1


def load_dialogs(path):
    doc = minidom.parse(path)
    return {d.getAttribute("id"): d for d in doc.getElementsByTagName("dialog")}


class SectionLabelRule(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dialogs = load_dialogs(os.environ.get("EXPORT", DEFAULT_EXPORT))

    def test_original_cxswantrag05_loest_aus(self):
        # Belegt per Browser-Test: Fehler 'reading label'
        d = self.dialogs["CXSWAntrag05"]
        self.assertEqual(len(labeled_sections(d)), 3)
        self.assertTrue(rule_fires(d))

    def test_repariert_cxswantrag05ss_loest_nicht_aus(self):
        # Belegt per Browser-Test und Smoke-Test: kein Fehler
        self.assertEqual(labeled_sections(self.dialogs["CXSWAntrag05SS"]), [])

    def test_cxjumpss_loest_nicht_aus(self):
        self.assertFalse(rule_fires(self.dialogs["CXJumpSS"]))

    def test_labels_im_zweiten_reiter_zaehlen_nicht(self):
        xml = ('<dialog id="X"><tabgroup id="g"><tab id="t1"><section id="a"/></tab>'
               '<tab id="t2"><section id="b" label="B"/><section id="c" label="C"/></tab></tabgroup></dialog>')
        d = minidom.parseString(xml).documentElement
        self.assertEqual(labeled_sections(d), [])

    def test_dialog_ohne_reiter_zaehlt_nicht(self):
        xml = '<dialog id="X"><section id="a" label="A"/><section id="b" label="B"/></dialog>'
        d = minidom.parseString(xml).documentElement
        self.assertFalse(rule_fires(d))

    def test_ein_label_im_ersten_reiter_loest_nicht_aus(self):
        # Belegt per Browser-Test (Modus onelabel)
        xml = ('<dialog id="X"><tabgroup id="g"><tab id="t1"><section id="a" label="A"/><section id="b"/></tab>'
               '<tab id="t2"/></tabgroup></dialog>')
        d = minidom.parseString(xml).documentElement
        self.assertFalse(rule_fires(d))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].endswith(".xml"):
        os.environ["EXPORT"] = sys.argv.pop(1)
    unittest.main(verbosity=2)
