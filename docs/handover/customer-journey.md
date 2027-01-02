# Kundresa och medlemskap — överlämning

**Migrerat startankare (historisk evidens, inte en ny statusattest).** Bas: `99d28211aae879877dfbdbeeef397acf33be962a`. Läs aktuell main, berörda PR och runbook; äldre eller ofullständigt ankare ersätter inte färsk verifiering.

## Startankare — V1

Betalningsimplementation parkerad tills V1-kärnfunktionerna finns; separat identitet/session/rättigheter. Kontrollera efterföljande kundresa-PR.

- [Exakt befintligt handoveravsnitt (bascommit)](https://github.com/dahlinrobert-lgtm/Skog/blob/99d28211aae879877dfbdbeeef397acf33be962a/docs/AI_HANDOVER.md#L13007-L13014): 2026-12-20 – V1 komplett kundresa: signerad releaseklient, betalning parkerad.
- [Källstatus](../SKOGSKOLL_SOURCE_STATUS.md), [dataöversikt](../SKOGSKOLL_DATA_OVERVIEW.md), [backlog](../PROJECT_BACKLOG.md).

## Fortsatt dokumentation

Lägg en kort daterad revision här med work-ID, faktisk base/head/PR, verifierad evidens, begränsningar/HOLD och nästa konkreta steg. Länka detaljerad runbook; bevara tidigare revisioner. Ändra inte andra arbetsområdens filer eller det centrala indexet rutinmässigt.


## 2027-01-02 — PM035-MAP-FLOW-001: object-centric map in customer flow

Base `5cde1827028808a9446f8a89cb6765763eed0244`; [#2860](https://github.com/dahlinrobert-lgtm/Skog/pull/2860) verified merged. Owner's revised journey: geometry-only white 25×25 preview, contextual half map, full map with return bar, finger-up previous/finger-down next in identical filtered ordering. [Design/isolated reducer and tests](../PM035_OBJECT_MAP_FLOW_20270102.md), 25/25 local PASS incl 10 retained, 20/20 source blob checks. No independent product map navigation in proposed scope; preserve previous prototypes and actual product untouched. Next MF2 settle real scale/overflow/touch and prepare bounded synthetic UI integration, MF3 real data/basemap subject to separate rights and runtime authorization. No actual browser, geo data or map provider, no release; frozen nine symbols untouched. Existing customer journey/security/rights and beta gates unchanged.
