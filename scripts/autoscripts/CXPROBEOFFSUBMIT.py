# CXPROBEOFFSUBMIT: Diagnose. Schreibt die impliziten Variablen eines Script-Aufrufs als CXLICDATA-Zeile (PERSONID=CXPROBE).
from psdi.server import MXServer
names = sorted([k for k in globals().keys() if not k.startswith('_')])
info = []
for n in ('mbo', 'offeringAttributes', 'launchPoint'):
    if n in globals():
        try:
            o = globals()[n]
            info.append(n + '=' + (o.getName() if hasattr(o, 'getName') else unicode(o)))
        except Exception as e:
            info.append(n + '?')
ss = MXServer.getMXServer().getMboSet("CXLICDATA", MXServer.getMXServer().getSystemUserInfo())
m = ss.add()
m.setValue("PERSONID", "CXPROBE", 11L)
m.setValue("DESCRIPTION", (u"%s | %s" % (",".join(info), ",".join(names)))[:250], 11L)
ss.save()
ss.close()
