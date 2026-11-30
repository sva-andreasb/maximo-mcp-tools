# Jython Script for SCCD
# Name: CXJUMPTOAPP
# Beschreibung: Springt über einen Button in eine andere Anwendung
# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)
# Version 1.0
#

from psdi.webclient.system.controller import WebClientEvent
from psdi.server import MXServer
service = service #type: ignore
action = 'ASSET' #type: ignore
mbo = mbo #type: ignore

service.log_info("Jumping to App " + action)


if service.webclientsession():
    if MXServer.getMXServer().isValidApp(action):
        event = WebClientEvent("changeapp",service.webclientsession().getCurrentApp().getApp(),action,service.webclientsession())
        service.webclientsession().queueEvent(event)
    else:
        service.log_error(action + " is not a valid app")
else:
    service.log_error("No WebClientSession found")