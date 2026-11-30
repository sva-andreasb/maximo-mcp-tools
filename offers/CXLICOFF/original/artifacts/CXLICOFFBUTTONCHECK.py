#CXLICOFFBUTTONCHECK

def buttonYes():
  if mbo.getBoolean("YES"):
    mbo.setValue("NO",False)
def buttonNo():
  if mbo.getBoolean("NO"):
    mbo.setValue("YES",False)

if launchPoint in ('CLYYES','CLNYES'):
  buttonYes()
elif launchPoint in ('CLYNO','CLNNO'):
  buttonNo()