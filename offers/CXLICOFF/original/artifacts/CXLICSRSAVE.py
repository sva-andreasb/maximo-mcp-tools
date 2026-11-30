#CXLICSRSAVE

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

sr = mbo.getMboSet("SR").getMbo(0) #mbo -> offeringAttributes
yesSet = sr.getMboSet("CXLICOFF_YES")
noSet = sr.getMboSet("CXLICOFF_NO")

yesMbo = yesSet.moveFirst()
while yesMbo:
  service.log(u"on yesMbo with ID {} - Yes {} - No {} - Modified {} - tobeAdded {}".format(yesMbo.getInt("CXLICDATAID"),yesMbo.getBoolean("YES"),yesMbo.getBoolean("NO"),yesMbo.isModified(),yesMbo.toBeAdded()))
  if yesMbo.isModified() and not yesMbo.toBeAdded():
    yesMbo.setValue("MODIFIED",True)
    if yesMbo.getBoolean("NO"):
      moveData(noSet,yesMbo)
      yesMbo.delete()
  yesMbo = yesSet.moveNext()

noMbo = noSet.moveFirst()
while noMbo:
  service.log(u"on noMbo with ID {} - Yes {} - No {} - Modified {} - tobeAdded {}".format(noMbo.getInt("CXLICDATAID"),noMbo.getBoolean("YES"),noMbo.getBoolean("NO"),noMbo.isModified(),noMbo.toBeAdded()))
  if noMbo.isModified() and not noMbo.toBeAdded():
    noMbo.setValue("MODIFIED",True)
    if noMbo.getBoolean("YES"):
      moveData(yesSet,noMbo)
      noMbo.delete()
  noMbo = noSet.moveNext()
  
yesSet.save()
noSet.save()
mbo.getThisMboSet().save()