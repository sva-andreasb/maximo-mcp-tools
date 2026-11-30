#CXLICOFFSRCHANGES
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
    dataSet.setWhere("CXLICDATAID = {}".format(workMbo.getInt("CXLICDATAID")))
    dataSet.reset()
    if dataSet.isEmpty():
      raise Exception("data not found")
    dataMbo = dataSet.moveFirst()
    dataMbo.setValue("YES",workMbo.getBoolean("YES"))
    dataMbo.setValue("NO",workMbo.getBoolean("NO"))
    dataSet.save()
  finally:
    dataSet.cleanup()
ld = []
sr = offeringAttributes.getMboSet("SR").getMbo(0)

yesSet = sr.getMboSet("CXLICOFF_YES")
yesMbo = yesSet.moveFirst()
ld.append(u"<b>From Yes Table</b>:")
while yesMbo:
  check(yesMbo)
  yesMbo = yesSet.moveNext()

noSet = sr.getMboSet("CXLICOFF_NO")
noMbo = noSet.moveFirst()
ld.append(u"")
ld.append(u"<b>From No Table</b>:")
while noMbo:
  check(noMbo)
  noMbo = noSet.moveNext()

sr.setValue("DESCRIPTION_LONGDESCRIPTION",u"{}".format(u'<br />\n'.join(ld)))