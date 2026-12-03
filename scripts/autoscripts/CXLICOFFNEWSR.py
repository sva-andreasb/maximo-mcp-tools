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
# 2026-12-03: kein eigenes save() mehr. In Self Serve (CDUIDRAFTCR) speicherte das die SR vorzeitig,
# die SR bekam dann keinen Warenkorb (PMSCCRID leer) und das Absenden scheiterte mit "cr is null".
# Die Zeilen werden mit der Entwurfs-SR in derselben Transaktion gespeichert.
#yesSet.save() #needs to be saved so data validation in further scripts work correctly
#noSet.save()
