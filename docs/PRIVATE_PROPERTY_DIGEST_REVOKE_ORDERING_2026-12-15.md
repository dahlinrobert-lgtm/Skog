# Syntetisk verifiering av digest kontra signerad återkallelse – 2026-12-15

## Bakgrund – verifierade GitHub-resultat

- [PR #1518](https://github.com/dahlinrobert-lgtm/Skog/pull/1518) är mergad i `af89bcad7cc4eaa1e8b29c3a33414617230d9fce`.
- [Private property digest cost diagnostic #1](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/49594833883) är **success i båda jobben**, men inte en produktions- eller kapacitetsgrind.
- **200 000 syntetiska rader, en läsare:** fyra lyckade uppslag under last; inga nekanden; 2 643,813 ms låshållning, varav 2 637,847 ms uppmätt full-byte-digest (metadata 581,514 ms; privat snapshot 1 003,974 ms; källindex 1 052,359 ms); fem av fem post-CAS-uppslag spärrades.
- **200 000 syntetiska rader, åtta sekventiellt uppvärmda läsare:** nio lyckade lastuppslag, två läsare nekades efter SQLite-låstimeout; 5 236,691 ms låshållning, varav 5 222,341 ms uppmätt digest (metadata 1 165,926 ms; privat snapshot 2 011,685 ms; källindex 2 044,730 ms); 40/40 spärrade post-CAS, varav **endast 30** från fortsatt aktiva läsare.
- De jämförbara kvoterna är ungefär 99,8 % respektive 99,7 % av *uppmätt aggregerad låshållning*. De utgör varken isolerad CPU-hashtid eller SLA och tillåter inte att full SHA-256 hoppas över.

## Kontrakt som måste bevaras

Nuvarande `GenerationReader.search` börjar en SQLite `BEGIN IMMEDIATE`-transaktion, verifierar utgivarens fingerprint, rotationsgolv samt generations- och pinnat dataset, och kör därefter `ReusableSnapshot.search` **före transaktionsslut**. Innerläsaren utför full-byte SHA-256 på både källdata och privat snapshot samt initial census/integritet. Signerad administrativ CAS använder samma lås. En av de viktigaste säkerhetsgränserna är därför att en redan påbörjad, auktoriserad läsning inte passerar en färdig återkallelse medan dess innehållskontroll fortfarande pågår.

## Avgränsade regressioner i detta PR-spår

Fyra fristående offline-tester använder verklig signerad `AdminCAS`, samma ledger som aktuell läsare samt riktig selektiv SQLite/snapshot med oförändrad digestimplementering. Endast **tillfällig testinstrumentering** pausar den första digestfunktionen eller injicerar ett OSError. Testerna täcker:

1. **Läsning först:** digestrutinen är pausad *efter* att ledgerlåset tagits; en konkurrerande signerad revoke kan börja vänta men får inte bli klar förrän den fullständiga läsningen har slutförts. Förväntad sökparitet bevaras. Alla fem sökningar efter commit nekas.
2. **Revoke först:** admininstruktionen genomförs med korrekt signatur innan läsningen. Ingen digestfunktion får över huvud taget anropas; fem sökningar blockeras och samma admininstruktion kan inte återanvändas.
3. **Hashfel före revoke:** ett injicerat OSError ska ge exakt fail-closed, stänga läsaren och inte mutera administrativt tillstånd eller förbruka CAS-instruktionen. Därefter kan legitim signerat revoke genomföras.
4. **Hashfel medan revoke väntar:** läsaren går fail-closed under pågående arbete, varefter den signerade återkallelsen kan färdigställas och samtliga efterföljande uppslag nekas.

Inga säkerhetsgränser, lås, timeout (5 sekunder), signerade nycklar, lagringsfiler, produktionskod eller rättighetsvillkor ändras. Ingen Azure-åtkomst, riktiga fastighetsuppgifter eller kundpublicering.

## Verifieringsgrind och nästa konkreta steg

CI ska använda befintlig Python 3.12 och låsta, hashverifierade kryptoberoenden, köra de fyra nya testerna tillsammans med befintliga admin-, ledger-, drift- och manipulationskontroller, och sedan de korta oförändrade syntetiska benchmarkarna. Endast godkänd **slutlig PR-head** får beskrivas som verifierad.

Efter grön PR-CI: granska om eventuella förändringar i `main` påverkar mergebarhet och merga. Därefter bedöms en separat **prototyp** av en läsartillståndsmaskin med verifierat snapshot och atomisk revocation-admission/serving-lease, inklusive processkrasch, utfärdarnyckelrotation och återkallelse under pågående leverans. Flytta **inte** hashing utanför låset förrän detta nya kontrakt bevisligen upprätthåller samma säkerhetsordning och originaldata-/pinintegritet. Åtta läsare och 200k syntetiska rader måste åter testas efter varje framtida experimentell arkitekturändring.

`AI_HANDOVER.md` uppdateras i en separat dokumentations-PR [#1520](https://github.com/dahlinrobert-lgtm/Skog/pull/1520) för att undvika återkommande mergekonflikter med parallella utvecklingsspår; den PR:en redovisar baslinjemätningen, medan denna fil beskriver det efterföljande säkerhetstestet.
