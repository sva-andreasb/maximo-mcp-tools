#CXLICOFFNEWSR
def add(addSet,addMbo,ticketid):
  service.log('add')
  td = addSet.addAtEnd()
  td.setValue("TICKETID",ticketid)
  td.setValue("CXLICDATAID",addMbo.getInt("CXLICDATAID"))
  td.setValue("DESCRIPTION",addMbo.getString("DESCRIPTION"))
  td.setValue("YES",addMbo.getBoolean("YES"),td.NOACTION)
  td.setValue("NO",addMbo.getBoolean("NO"),td.NOACTION)
  td.setValue("MODIFIED",False)

sr = offeringAttributes.getMboSet("SR").getMbo(0)
ticketid = sr.getString("TICKETID")
yesSet = sr.getMboSet("CXLICOFF_YES")
noSet = sr.getMboSet("CXLICOFF_NO")
service.log('got sets')
# Take all Data belonging to the affectedperson and put it in one of the two offering tables
dataSet = sr.getMboSet("CXLICDATA")
dataMbo = dataSet.moveFirst()
while dataMbo:
  service.log('iterate')
  if dataMbo.getBoolean("YES"):
    add(yesSet,dataMbo,ticketid)
  elif dataMbo.getBoolean("NO"):
    add(noSet,dataMbo,ticketid)
  else:
    add(yesSet,dataMbo,ticketid)
  dataMbo = dataSet.moveNext()
yesSet.save() #needs to be saved so data validation in further scripts work correctly
noSet.save()