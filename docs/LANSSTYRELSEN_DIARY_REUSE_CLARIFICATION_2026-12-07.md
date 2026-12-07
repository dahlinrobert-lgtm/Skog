# Länsstyrelsens besked om webbdiariet – användning och hämtning

**Dokumenterat:** 2026-12-07  
**Källa:** Skriftligt svar från Marcus Ericson, förvaltningsledare, Förvaltningsobjekt Gemensamt handläggningsstöd, Länsstyrelsen.  
**Tjänst:** Länsstyrelsens webbdiarium, https://diarium.lansstyrelsen.se/default.aspx

## Sammanfattning av myndighetens besked

Länsstyrelsen anger följande:

- Webbdiariets uppgifter är offentliga.
- Sökning och läsning via webbdiariets vanliga gränssnitt är tillåten när användningen motsvarar normalt mänskligt användande och inte stör tjänstens tillgänglighet eller prestanda.
- Myndigheten anger inga exakta tröskelvärden för antal sökningar eller frekvens, men kräver stor återhållsamhet.
- Automatisering, web scraping och upprepade belastande anrop kan försämra tillgängligheten eller utlösa tekniska skyddsmekanismer.
- Det finns inget hinder mot att spara ned och lokalt bearbeta offentligt publicerade uppgifter för egna jämförelser över tid.
- Länsstyrelsen ställer inga särskilda avtalsvillkor för vidareutnyttjande, inklusive kommersiell användning, av de offentliga uppgifter som publiceras öppet i webbdiariet.
- Webbdiariet är ett sökbart gränssnitt för allmänheten, inte en garanterad datakälla med servicenivåavtal för kommersiella tjänster.

## Bedömning för Skog/Skogskoll

Beskedet är positivt och undanröjer en viktig osäkerhet kring lokal lagring, historisk bearbetning och kommersiellt vidareutnyttjande av de offentliga uppgifter som webbdiariet faktiskt publicerar.

Det ger stöd för att använda diariedata som analysunderlag i Skogskoll, exempelvis för att bevara historiska observationer, identifiera nya eller ändrade ärenden och göra jämförelser över tid. Beskedet innebär däremot inte att Länsstyrelsen garanterar fullständighet, tillgänglighet, uppdateringsfrekvens eller servicenivå för en kommersiell tjänst.

## Viktig teknisk och operativ begränsning

Beskedet ska inte tolkas som ett godkännande av automatiserad insamling. Länsstyrelsen varnar uttryckligen för automatisering, scraping och upprepade anrop som kan belasta webbdiariet.

Därför gäller tills vidare:

1. Skala inte upp eller öka frekvensen i befintlig automatiserad hämtning med stöd av detta besked.
2. Behandla befintlig historik som insamlade observationer; bevara original och proveniens.
3. Fortsätt inte med automatiserad livehämtning som om den vore godkänd. Den befintliga tekniska lösningen och dess belastningsprofil behöver bedömas separat.
4. Undersök i första hand om Länsstyrelsen kan erbjuda eller uttryckligen godkänna ett lämpligt datauttag, API eller en mycket begränsad insamlingsmetod.
5. Om en metod senare godkänns ska den ha låg och kontrollerad frekvens, begränsade sökningar, backoff vid fel, tydlig avbrytning vid skyddssignaler och fail-closed-hantering av ofullständiga sökningar.
6. Uteblivna träffar får aldrig tolkas som att ett tidigare ärende har raderats eller avslutats. Historik och observationstidpunkter ska bevaras.

## Vad beskedet inte fastställer

- Det ger inte tillstånd till obegränsad eller schemalagd scraping.
- Det anger inte någon tillåten maxfrekvens eller något antal sökningar.
- Det garanterar inte att webbdiariet är komplett, stabilt eller lämpligt som ensam kommersiell datakälla.
- Det är inte ett servicenivåavtal eller en garanti för framtida åtkomst.
- Det avgör inte andra frågor om personuppgiftsbehandling, dataminimering eller hur uppgifter ska presenteras i en kundtjänst.

## Rekommenderat nästa steg

Pausa uppskalning av automatiserad hämtning och skicka vid behov en avgränsad följdfråga till Länsstyrelsen om en godtagbar metod för lågintensiv historisk insamling eller ett maskinläsbart uttag. Under tiden kan redan insamlade och validerade observationer användas för lokal utveckling och analys inom tillämpliga dataskyddsregler.



## Föreslagen insamlingspolicy (2026-12-07)

En tvåfasig modell har tagits fram i `docs/LANSSTYRELSEN_DIARY_COLLECTION_POLICY.md`: först en begränsad inventering av sökbar historik (cirka sex månader är tills vidare endast en planeringspremiss), därefter försiktig löpande bevakning via roterande, smala län-/sökfraskombinationer. Policyn innehåller en-session-i-taget, väntetider, stopp/backoff vid skyddssignaler, fail-closed för ofullständiga sökningar och append-only historik.

GitHub main har redan daglig all-länssökning 04:17 UTC och daglig ärendehandlingsinsamling 05:43 UTC. Befintlig drift är inte godkänd genom myndighetens svar. Requestvolym ska mätas från befintliga loggar innan frekvens eller rotation beslutas. Inga workflow-scheman ändras i denna PR.
