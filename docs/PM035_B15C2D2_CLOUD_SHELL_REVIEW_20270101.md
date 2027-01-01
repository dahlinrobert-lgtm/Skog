# PM-035 B15c.2a-D2 – dokumentär Cloud Shell-kandidatbedömning

Bas `a206713bc00df7c92d4a657c099aa6fef8b2cfa2`; [#2841](https://github.com/dahlinrobert-lgtm/Skog/pull/2841) mergad. Ägaren valde alternativ A (befintlig tillgång till molnbaserade kommandoskal rapporterad, inte verifierad kontokonfiguration) och godkände dokumentär kvalificering utan installation, nya molnresurser eller tillkommande kostnad. Endast offentliga produktdokument och repo, ingen session, autentisering, resurs-/kontoinventering, kommando, trafikprov, uppladdning eller runtime. Status **DOCUMENTARY_REVIEW_COMPLETE / ACTUAL_HOLD / NOT_RUN**.

## Underlag och avgränsning

[D-design](PM035_B15C2D_STATIC_BROWSER_DESIGN_20270101.md) bevaras: exakt 10 renderingsfiler (160083 byte), 13 tidigare källidentitetskontroller, 30 faktiska fall ännu NOT_RUN. R01–R09/N01–N03 gäller oförändrat. Bedömningen avser standardtjänster, inte en observerad session eller en redan etablerad kundstyrd VM/isolering. Officiella dokument lästa via webbsökning 2027-01-01; inte kontospecifika garantier eller bevis om faktisk runtime, konfiguration eller billing.

| Dokument | Dokumentärt fynd |
|---|---|
| [Microsoft: overview](https://learn.microsoft.com/en-us/azure/cloud-shell/overview?view=azure-cli-latest) | Tillfällig hanterad Linux-host; Bash/PowerShell är två gränssnitt, inte två separat kvalificerade värdar. Azure-verktygen använder autentisering. Hostberäkning avgiftsfri enligt dokumentet; lagringskostnad kan tillkomma. |
| [Microsoft: FAQ](https://learn.microsoft.com/en-us/azure/cloud-shell/faq-troubleshooting) | Oprivilegierad användare, ingen sudo; inaktivitetstimeout 20 min. Interaktivt förvaltningssyfte, inte generell beräkningsplattform. Dokumenterade utgående IP-vägar; ej no-egress. |
| [Microsoft: ephemeral](https://learn.microsoft.com/en-us/azure/cloud-shell/get-started/ephemeral) | Session utan monterat lagringskonto möjlig; sessionens filer bevaras inte. Kräver registrerad provider; ingen registrering eller start här. |
| [Microsoft: virtual network](https://learn.microsoft.com/en-us/azure/cloud-shell/vnet/overview) | Standardcontainern ligger i Microsofts nät. Kundstyrt VNet-alternativ har särskilda infrastruktur- och Relay-kostnader; inte nominerat och inte godkänt. Privat nät i sig ger inte total egress-deny. |
| [Google: how it works](https://docs.cloud.google.com/shell/docs/how-cloud-shell-works) | Google-hanterad temporär Debian-baserad VM, standardmiljön container. Dokumenterad root-access inom tilldelad miljö; veckovis imageuppdatering. 5 GB beständig hemkatalog i normalläge, ephemeral möjligt. Projektkontext kan ärvas; verktyg med credentialbehov kan begära auktorisation. |
| [Google: quotas and limits](https://docs.cloud.google.com/shell/docs/quotas-limits?hl=en) | Interaktiv tjänst, standardkvot 50 h/vecka, 40 min icke-interaktiv gräns och 12 h sessionsgräns enligt dokumentation. Inte en hard deadline för exakt W med cleanup-attest. Ingen kontospecifik kvot observerad. |

Microsofts två senare dokument visade en accessnotis men relevanta textavsnitt fanns i sökkällans öppnade publika utdrag. Ingen inloggning. Google-listan över verktyg bevisar inte en installerad eller godkänd browser; exakt binär, beroenden, version, provenance, rättigheter och isoleringsgranskning kvar för båda.

## Kontrollmatris (dokumentärt, ej actual capability)

| Gate | Azure Cloud Shell standard | Google Cloud Shell standard |
|---|---|---|
| R01 | Oprivilegierat shell; ingen namngiven separat skyddad E med kontroll över W. | Root inom tilldelad miljö är en möjlig teknisk förutsättning, inte bevis om en separat skyddad E. Kontroll utanför W ej visad. |
| R02 | Komplett dedikerat W och hierarki/admission ej visat. | Container/VM-beskrivning säger inget om exakt W-medlemskap och skyddad kontroll. |
| R03–R05 | Hårda samlade minnes-/swap-/taskgränser ej belagda för kandidat-W. | Samma; inga verifierade kontroller, inte inferera från root eller tjänstekvot. |
| R06 | Inaktivitetstimeout är inte oberoende CPU-/deadline-kontroll. | Sessions-/veckokvot är inte oberoende CPU-/deadline-kontroll. |
| R07 | Filshare/ephemeral är inte hård samlad privat scratchkvot. | Hemkatalog/ephemeral är inte hård samlad privat scratchkvot. |
| R08 | Separat begränsad E/A och privat kvot/custody ej visad. | Samma, inklusive beständig hemkatalog och ärvd projektkontext. |
| R09 | Återvinning av session är inte oberoende W kill/reap med full verifiering. | Samma. |
| N01 | Utgående nätvägar beskrivs; ingen exakt default-deny för alla W/E-vägar. | Ingen bevisad default-deny för alla W/E-vägar; auth-/projektkontext behöver separat avskiljning. |
| N02 | Ingen exakt runtime-/trustproveniens, eller verifierad lokal transport och avsaknad av verkligt nät. | Samma, även image-rollout måste särskiljas från exakt runtimeidentitet. |
| N03 | Ingen oberoende scoped egresscounter/cutoff/teardown- eller A-budgetbevis. | Samma. |

Samtliga tolv faktiska statusar kvar HOLD för båda kandidater. Google är dokumentärt mer intressant om framtida separat E/W/S/A-design ska prövas, men ingen sådan oberoende mekanism är nominerad. Azure är inte rekommenderad browserhost inom nuvarande scope. Google är inte heller godkänd browserhost; inga sudo-/containerexperiment, web preview, sessionstart eller inventering av browser som workaround. Ingen ny moln-/VM-/VNet-/Workstations-resurs eller kostnad föreslås i detta steg.

## Nästa steg och betalningsgräns

- B15c.2 faktisk browser: HOLD. Kräv trovärdig separat, redan tillgänglig kontrollmiljö eller separat ägarattesterad isoleringsdesign innan exakt runtime-proveniens och mätadapter kan kvalificeras. Inga ändrade B3/acquisition-, R/N- eller custody-grindar.
- Rekommenderad parallell beta-väg: förbered B15c.3b erkännandeprotokoll (samtycke, neutrala instruktioner, separat facit, observationsmall, privata resultat och fördefinierade kriterier) som endast repo-/offline-planering efter ägarval; inte faktiska deltagare, testpresentation eller insamling innan befintliga grindar. B15c.4-M först efter kvalificerade faktiska renderingsbilder; B15d före B16. Ingen PM-036 activation, beta eller produktion.
- Inga sessioner startade, inga molnanrop till konto/resurser, inga installationer, inga nya kostnader initierade; faktisk billing/usage inte inspekterad. Inga nya kod-/browsertester, tidigare 50/50 offline historiska; 0/30 B15c.2, 0 verkliga deltagare. AI-intake #2825 oförändrad; öppna review-issues, observerade review-PR och incoming-kataloger kontrollerade metadata-only, ingen relevant blockerande ny review observerad. Ingen Mistral-överföring.
- Dokumentationspreflight: 26 öppna PR observerade via direkt REST-lista (kort sida) och sökning, state/head/changed paths avstämda, inga filöverlapp; offline preflight READY_FOR_REVIEW, rådgivande ej atomiskt lås/merge. Endast denna rapport och design-handover, inga käll-/data-/workflowförändringar.
