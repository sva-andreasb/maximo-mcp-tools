# What we do

We have some offerings that just exists in order to be findable by the
users. These offerings have just a button which jumps to a specific
createsr application. This is for some more complex offerings like
requesting a dns entry or a firewall request.

# How we implemented this

We have a dialog that just displays a button which triggers a script.
Nothing really complicated. For a bit more simplicity i hardcoded the
script to jump into ASSET. Normally i am able to set the target
application on a field in the offering.

# Rebuilding

## Scripts

Script with action launchpoint „CXJUMPTOAPP“

\# Jython Script for SCCD

\# Name: CXJUMPTOAPP

\# Beschreibung: Springt über einen Button in eine andere Anwendung

\# Autor: Andreas Brieke, SVA GmbH (andreas.brieke@sva.de)

\# Version 1.0

\#

from psdi.webclient.system.controller import WebClientEvent

from psdi.server import MXServer

service = service \#type: ignore

action = 'ASSET' \#type: ignore

mbo = mbo \#type: ignore

service.log_info("Jumping to App " + action)

if service.webclientsession():

if MXServer.getMXServer().isValidApp(action):

event =
WebClientEvent("changeapp",service.webclientsession().getCurrentApp().getApp(),action,service.webclientsession())

service.webclientsession().queueEvent(event)

else:

service.log_error(action + " is not a valid app")

else:

service.log_error("No WebClientSession found")

## Dialog

We need this SigOption in PMSCOFFER and SRMSSCTR:

| Name        | Description         | Type                     |
|-------------|---------------------|--------------------------|
| CXJUMPTOAPP | Jump to Application | Action invoked in the UI |

Grant Access for this to (MAX)EVERYONE in both apps.

Go to application designer and export PMSCOFFER. Edit the file and
insert dialog from dialog-cxonlylinkbutton.xml. Re-Import PMSCOFFER.xml

## Offering

Create a new offering CXJUMP. This needs no attributes and will have the
custom dialog CXOnlyLinkButton

# Using the offering

Just open the offering and push the button. It should direct you to
ASSET application
