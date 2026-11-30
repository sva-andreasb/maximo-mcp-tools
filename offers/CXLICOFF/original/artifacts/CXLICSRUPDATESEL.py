#CXLICSRUPDATESEL
def updateSelection(relation,field,value=True,unselect=True):
  service.log(u"updateSelection for relation {} field {}".format(relation,field))
  if relation is None or field is None:
    raise Exception("erraneous call")
  # Get Selected Licenses
  selSet = mbo.getMboSet(relation)
  selected = selSet.getSelection()
  selectedIt = selected.iterator()
  while selectedIt.hasNext():
    curLic = selectedIt.next()
    curLic.setValue(field,value)
  if unselect:
    selSet.unselectAll()

service.log(u"on mbo {}".format(mbo.getName()))
if launchPoint == "CXLICOFFYYES":
  updateSelection("SR.CXLICOFF_YES","YES")
if launchPoint == "CXLICOFFYNO":
  updateSelection("SR.CXLICOFF_YES","NO")
if launchPoint == "CXLICOFFNYES":
  updateSelection("SR.CXLICOFF_NO","YES")
if launchPoint == "CXLICOFFNNO":
  updateSelection("SR.CXLICOFF_NO","NO")