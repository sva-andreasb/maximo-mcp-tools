# Jython Script for SCCD
# Name: CXOFFFEA_CALCULATE
# Beschreibung: Kalkuliert Summe für Angebot CXFEA
# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)
# Version 1.1
#
from java.text import NumberFormat
from java.util import Locale
offeringAttributes = mbo #type: ignore
sr = offeringAttributes.getMboSet("SR").getMbo(0)

numFormat = NumberFormat.getNumberInstance(offeringAttributes.getUserInfo().getLocale())
numFormat.setMinimumFractionDigits(2)
numFormat.setMaximumFractionDigits(2)

calcSet = sr.getMboSet("CXEXPENSES")
sum = 0
calc = calcSet.moveFirst()
while calc:
    if not calc.toBeDeleted():
        sum = sum + (calc.getInt("AMOUNT") * calc.getDouble("PRICE"))
    calc = calcSet.moveNext()
offeringAttributes.setNewValue("CXFEA_GESAMTBRUTTO",numFormat.format(sum))

gFormat = NumberFormat.getNumberInstance(Locale.GERMAN)
gFormat.setMinimumFractionDigits(2)
gFormat.setMaximumFractionDigits(2)
offeringAttributes.setNewValue("CXFEA_GERMANBRUTTO",gFormat.format(sum))