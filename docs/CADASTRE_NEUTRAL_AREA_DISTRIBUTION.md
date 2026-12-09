# Neutral redovisning av avverkningsområdets geografiska fördelning

## Målbild

När användaren söker på en eller flera fastigheter ska Skogskoll hitta utförda avverkningsområden som har en kvalificerad geografisk överlappning med minst en sökt fastighet. För varje sådant avverkningsområde ska resultatet redovisa samtliga kvalificerade fastighetsreferenser som överlappar området, även om vissa av dem inte ingick i sökningen.

Tjänsten beskriver geometri, inte juridisk tillhörighet. Ingen kandidat utses till huvudfastighet och procentandelar är varken sannolikheter eller juridiska allokeringsandelar.

## Procentmått

För varje avverkningsområde och fastighetsreferens beräknas:

`unik skärningsyta för referensen / avverkningsområdets totala yta * 100`

Flera källfeatures med samma registerenhetsreferens sammanförs endast genom en tillfällig in-memory union av deras skärningsgeometrier. Detta undviker dubbelräkning när samma fastighet representeras av flera överlappande features. Källfeatures och källgeometrier ändras inte.

## Överlapp mellan olika fastighetsreferenser

Olika registerenhetsreferenser kan själva ha överlappande källgeometrier. Därför kan de redovisade fastighetsandelarna tillsammans överstiga 100 %. Detta ska inte normaliseras bort. Beräkningen redovisar separat:
- unionen av alla kvalificerade kandidatytor;
- yta utanför unionen av kvalificerade kandidater;
- eventuell överlappningsöverskjutning mellan olika registerenhetsreferenser.

Summan av fastighetsandelarna är alltså inte nödvändigtvis 100 %. En yta utanför kvalificerade kandidater kan bero på luckor, skärningar under analysgränsen eller objekt som exkluderats av semantiska regler; den ska inte beskrivas som säkert oregistrerad.

## Söksemantik

- En fastighet söks: visa alla avverkningsområden som överlappar den sökta fastigheten och redovisa hela fördelningen för varje område.
- Flera fastigheter söks: visa unionen av avverkningsområden som berör minst en sökt fastighet, utan dubbletter. För varje område redovisas fortfarande alla kvalificerade överlappande fastigheter.
- Fastigheter utanför sökurvalet får visas i fördelningen när de geografiskt överlappar samma avverkningsområde.
- Sökningen ska inte filtrera bort övriga fastigheter ur områdets fördelning.

## Kvalificering och begränsningar

Nuvarande matchningsregler för vanliga fastighetsområden och analysgränsen 0,01 m² behålls. Semantiskt exkluderade objekt, exempelvis outrett och samfällighetsområden, blir inte automatiskt vanliga fastighetskandidater. De kan behöva separat neutral redovisning i senare steg.

Måtten beskriver bara de geometrier och objekt som ingår i det tillgängliga underlaget. De avgör inte ägande, rättigheter, utförd avverkning på juridisk fastighet eller källans fullständighet.

## Implementerad prototyp

PR:n lägger till en separat beräkningsfunktion i den befintliga read-only matcharen. Den beräknar unika skärningsytor per referens med in-memory union och redovisar överlapp mellan referenser och yta utanför kvalificerade kandidater. Befintliga featurevisa matchningsrader och matchningsstatusar behålls. Kundvisning, sök-API och publicering ändras inte.

## Tester

Syntetiska tester ska täcka:
- flera överlappande källfeatures med samma referens (ingen dubbelräkning);
- överlapp mellan två olika referenser (andelar får överstiga 100 %, ingen normalisering);
- del av avverkningsområdet utanför kvalificerade kandidater.
