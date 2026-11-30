# Analyse 2026-11-30 (script_cxssofferanalyze v1.0.1, ohne Parameter)

8 Angebote analysiert, 4 ok, 4 defekt. Alle 4 defekten Angebote: Präsentation CUSTOM,
`worksInSelfServe=false`, einziger automatisch reparierbarer Befund `PRESENTATION_DEFAULT`.

| ITEMNUM | Beschreibung | Dialog-ID | Fehler (Beans) | Custom-Events (fachlich relevant) |
|---|---|---|---|---|
| CXFEA | Refund and Expenses | CXFEA | PmScInputSpecBean, 2x PmScExtendedTooltipBean, IEMSWDPmScComplexItemBean (Tabelle) | `CXCALC`, `deleteRow` |
| CXJUMP | Jump to Application | CXOnlyLinkButton | PmScInputSpecBean, PmScExtendedTooltipBean | `CXJUMPTOAPP` |
| CXLICOFF | LicOff Demo | CXLICOFF | PmScInputSpecBean, PmScExtendedTooltipBean | `CXLICOFFYYES/YNO/NYES/NNO/SAVE`, `toggleselectrow` |
| CXSWANTRAG | Software Request | CXSWAntrag05 | PmScInputSpecBean, 3x PmScExtendedTooltipBean | `CXLAUNCH_ANFNEU` |

Standard-Events in allen (addtofav, deletefav, rateoffering, shippingInfo,
pmscsh_viewattachments) sind Self-Service-Center-Komfort und für die Migration nachrangig.

Hinweise des Tools:
- Kein `hidden`-Attribut auf ITEMSPEC, Prüfung HIDDEN_MANDATORY übersprungen.
- Keine Katalog-Zuordnungstabelle gefunden, Katalogprüfung übersprungen.
- LONGDESC-Bindings: Kürzung auf 255 Zeichen in älteren Ständen (APAR DT454189).

`script_cxlicoffapi` (REST-Fassade CXLICOFF) antwortet ohne Parameter mit
`{"action":"load","error":"Parameter 'ticketid' fehlt"}`, erwartet also `ticketid`
(der MCP-Tool-Eintrag deklariert aktuell keine Parameter, das muss am Script nachgezogen werden).
