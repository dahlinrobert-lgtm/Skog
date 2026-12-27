# Life2Taiga — befintlig rättighetsevidens före eventuell uppföljning

2026-12-27. Skog main `0338a5ce493924eebbb6d45a1196511b9e8ba956`. Ägarens uttryckliga önskemål: inventera redan tillgänglig licensinformation före eventuellt mejl. **Ny positiv dokumentär evidens för export och egen analys; ingen verifierad exakt licens eller releaseauktoritet. Ingen ny kontakt skickad.**

## Befintliga repo-underlag

| Dokument (blob på granskad main) | Slutsats |
|---|---|
| [Layer 13-granskningen 29 november](source-rights-reviews/2026-11-29-life2taiga.md) `51df4d8d178deb63724a91b2ff779f6a57c45fc7` | Okänd lagerspecifik licens, projektkoordinator ej bevisad rättighetsägare. |
| [Rättighetsmatris](rights-and-restrictions-matrix.md) `1967e4b6a87bdefebd3b697c28903c6a17c24de7` | Gul, egen licens per projektlager. |
| [Länsstyrelsens kommersiell granskning 1 november](lansstyrelsen-commercial-use-review-2026-11-01.md) `13f709e758a18a8bd4a000c4db41ae0f4de649f5` | CC0 som generell utgångspunkt, inte verifierad för Life2Taiga. |
| [Myndighetskällor kommersiell granskning](agency-data-commercial-use-review-2026-11-01.md) `1253d0a4c234d806336b9b7cdef606b4308197fc` | Exakt metadata krävs; annan licens ej överförbar. |
| [Öppna data och kommersiell användning](open-data-and-commercial-use.md) `cf97139cb66f995af7ba7f39149fc951fabcd60f` | Life2Taiga gul; ingen verifierad kommersiell licens/återdistribution. |
| [Källregister](../data-platform/config/sources.yml) `0d9135d808f518a96d06c910eeae01b91a3beabb` | Två skilda source IDs refererar till samma tidigare externa layer 13: lifetaiga_actions och life2taiga_burns. Båda gul/okända villkor; inte två oberoende rättighetsbevis. |
| [P1c.0a](LANSSTYRELSEN_NATURE_P1C0A_RIGHTS_AND_SYNTHETIC_DECODE_2026-12-27.md) | Nytt osänt utkast ersätts som kontaktstrategi av eventuell uppföljning av befintligt ärende enligt nedan. |

## Befintligt ärende: administrativ, minimerad status

Riktad granskning av ägarens anslutna korrespondens, med exakt projekt-/lagnamn och sökning efter senare besked från relevanta myndigheter. Fyra meddelanden i en befintlig tråd, 29 november–2 december 2026. Den ursprungliga frågan avsåg det exakta externa lagret, kommersiell användning, historiska kopior och analys, export och attribution. Projektledningen hänvisade till GIS-samordnare och myndighetens bestämmelser; ägaren förtydligade syftet. Senaste besked 2 december innebar att frågan skulle tas upp 10 december. Inget senare sakbesked hittades i avgränsad sökning. Detta är inte bevis för att inget svar finns i andra kanaler, att mötet faktiskt ägde rum eller att tillstånd lämnats. Original och korrespondens kvar i ägarens e-post; inga namn, privata adresser, meddelande-ID:n, råmejl, bilagor eller citat överförda till repo. Nytt första mejl vore en dubblett. Ingen uppföljning har skickats.

## Ny offentlig dokumentär evidens

- [Life2Taigas externt publicerade WebbGIS](https://ext-webbgis.lansstyrelsen.se/cd35e760-0e9c-4e46-a94e-389a59c554be/): sökindexets text, observerad 27 december, identifierar exakt `Life2Taiga_v3_Extern/FeatureServer/13` och beskriver hur GIS-användare kan exportera lagret för egna bearbetningar/analyser samt attribut till Excel. Detta är positiv dokumentation för egen bearbetning och analys av just lagret, inte bara generell offentlig visning. Direkt öppning i webbsökningen gav ingen läsbar text; den indexerade beskrivningen är därför inte ett färskt fullständigt villkorsdokument. Inga features, attribut, kartpayload eller original lästes.
- [Länsstyrelsernas Geodatakatalog — licens per datamängd](https://gis.lansstyrelsen.se/geodata/geodatakatalogen/): officiell vägledning anger att specifika licenser framgår av datamängdens metadata. [Allmän geodatavägledning](https://gis.lansstyrelsen.se/geodata/) beskriver kostnadsfri tillgång men ersätter inte en bestämd licens.
- [Själva katalogen](https://ext-geodatakatalog.lansstyrelsen.se/GeodataKatalogen/): ett direkt offentligt browserförsök 27 december visade att katalogen låg nere och hänvisade till [driftinformation](https://gis.lansstyrelsen.se/driftinformation/). Ingen fullständig katalogfråga kunde göras. Sökmotorindex för Life2Taiga, lagernamn och katalogportaler gav inte en verifierad relevant metadata-post med entydig licens. Ingen slutsats om att posten saknas. Inga omvägar till källdata eller inloggning.
- [Officiell projektsida](https://www.lansstyrelsen.se/ostergotland/natur-och-landsbygd/skyddad-natur/naturvardsbranning/life2taiga.html) bekräftar fortsatt publicerad funktionsadress till projektledningen `life2taiga@lansstyrelsen.se`. Projektets kontakt och roll skiljs från mandat att licensiera datamängden. Ingen ny kontakt.

## Separat beslutsmatris

| Användning | Befintlig evidens | Status |
|---|---|---|
| Offentlig kartläsning/egen export | Exakt lager anges i extern WebbGIS-beskrivning | Positiv dokumentation, inte ny operationstillåtelse |
| Egen bearbetning/analys | Exakt exportändamål anges | Positiv dokumentation, exact purpose, privacy och historisk QA kvar |
| Permanent historisk lagring / retention | Frågat tidigare, inget sakbesked hittat | HOLD |
| Regelbunden automatiserad insamling/API-villkor | Inte fastställda | HOLD |
| Kommersiella derivat/customer display | Frågat tidigare, ingen lagerspecifik licens | HOLD |
| Råexport/vidaredistribution | Export för egen analys är inte ett besked om vidareutgivning | HOLD |
| Attribution, tredje part, känslig natur/persondata | Inte fastställda | HOLD |

Ingen ny juridisk bedömning eller green-release. Diary-besked för webbdiariet inte överförbart. C1c/P1c/P1d/DERIVATIVE-C/RELEASE-D fortsatt HOLD, verklig transport och data oförändrade.

## Rekommenderat nästa steg

P1c.0c: kontrollera en gång den specifika katalogposten när tjänsten åter är tillgänglig, innan eventuell uppföljning; om sakbesked fortfarande saknas, föreslå endast en kort fråga i befintlig tråd om resultatet från GIS-samordnaren, länk till exakt metadata/licens och eventuella villkor som återstår. Be om ägarens godkännande för att skicka uppföljningen; skicka inte den äldre upprepade förstafrågan. Ingen kontakt, insamling eller release i denna granskning. Separat från syntetisk lokal process-PASS i [P1c.0b](LANSSTYRELSEN_NATURE_P1C0B_BOUNDED_PROCESS_2026-12-27.md).
