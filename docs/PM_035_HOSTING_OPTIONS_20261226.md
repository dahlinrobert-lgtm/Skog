# PM-035 – Hostingvägar och avgränsad GitHub-spegling (024)

## Utgångsläge och observation 2026-12-26

#2456 verifierad merged, bas `6414ded01616388f047045c3c60139b46e919fcf`. Robert uppger att skogssikt.se finns och frågar om GitHub-spegling kan ersätta separat hosting. Domäninnehav, registrar, DNS, certifikat och nuvarande drift för domänen ej verifierade; ingen DNS- eller webbprobe genomförd. Läsning av main, AGENTS, källstatus, dataoverview, PM-regler, tidigare portal/hosting- och privata kvalificeringsplaner.

GitHub read-only repo-GET: Skog är public, default main och has_pages=true. Historiskt Pages-run [51785161542](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/51785161542) verifierat success (dynamic/pages/pages-build-deployment på b5e2e6dc0aed8e40f229bc44febdd8988fe1d71c). Tidigare dokumenterade ingångar [Skog](https://dahlinrobert-lgtm.github.io/Skog/) och [Skogskoll](https://dahlinrobert-lgtm.github.io/Skog/skogskoll/) är andra befintliga ytor, ej ny PM035-portal. Aktuell Pages Settings/source/custom domain ej verifierbara via connector (Pages endpoint ej tillåten); docs/index.html och docs/skogskoll/index.html finns men bevisar ej konfigurerad source. Ingen ny HTTP-/browserkontroll av publicerad sida. Privat separat kvalificeringsrepo: private, has_pages=false, default main vid read-only metadata; inte en host, ej föreslaget att ändra det. Ingen ändring av privata custody- eller runtimegrindar genom denna uppgift.

## Dokumentärt verifierade alternativ

| Alternativ | Åtkomst och syfte | Bedömning |
|---|---|---|
| A. Befintlig GitHub Pages | Publicerad statisk syntetisk designvisning, GitHub-adress, eventuellt separat subdomän efter beslut | Minst ny drift om offentlig demovisning uttryckligen accepteras. Inte privat beta. |
| B. Separat minimal public Pages-repo | Endast exakt godkända releasefiler från #2456-plan, ingen full repo/fork eller historik | Bättre separation från befintlig kund-/projektledaryta men ytterligare repo och publiceringsgräns. Endast om A inte räcker; inget repo skapat. |
| C. GitHub som källa + Azure Static Web Apps | Separat statisk utvecklingshost med serververkställd inbjudningsbaserad särskild roll; även icke-inbjuden inloggad användare nekas | Rekommenderad att kvalificera för privat ägarportal, inte valt/aktiverat. Free är dokumenterat för personal projects; aktuell prenumeration/plan, villkor, kostnad, role support och resurstillgång ej verifierade. Inga nya resurser. |
| D. Privat GitHub Pages | Privat publicering enligt GitHub Enterprise Cloud organisationskrav | Inte antas tillgängligt för personligt repo; inget Enterprise-köp föreslås. |

Officiella källor kontrollerade 2026-12-26:
- [GitHub Pages overview](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages): statiska filer, GitHub-adress och custom domain, Free för public repo.
- [Pages visibility](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site): privat visning kräver organisation med Enterprise Cloud; private repo är inte samma sak som private site.
- [Pages publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site): branch/folder eller Actions, push kan automatiskt publicera. [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits): inte driftplats för kommersiell SaaS/handel eller känsliga transaktioner. Projektdemo separat från kommersiell drift; även demosyfte och terms granskas före publicering.
- [Azure SWA hosting plans](https://learn.microsoft.com/en-us/azure/static-web-apps/plans): Free/Standard, GitHub-integration, SSL, custom domains; Free har inte private endpoint eller custom provider-registration. [Configuration](https://learn.microsoft.com/en-us/azure/static-web-apps/configuration) och [quotas](https://learn.microsoft.com/en-us/azure/static-web-apps/quotas): inbjudna custom roles och route access, Free begränsningar; vanlig authenticated-role betyder alla inloggade, inte ägar-only. Ingen prissättning eller kontoattest här.

## Spegling: endast färdig leverans, inte full repo

Auktoritativ källa fortsatt Skog/main och tidigare exakta revisionspinnar. Återanvänd #2456s in-memory layout och #2453s byteverifierare; inga nya generatorer, data- eller designsystem. Avsedd kandidat har exakt 20 planerade filer/233667 bytes/28 statiska referenser. Ingen full git clone/mirror, rådata, secret, originalfoto, kund-/projektdashboard, testverktyg, workflow, kvalificeringsartifact, externa fonter eller private repo-material i publiceringsscope. Offentlig källkod på GitHub är inte rättighets- eller publiceringsklarering. Särskild releasegranskning av exakt manifest, varje asset, märkning som syntetisk, villkor och risk för oavsiktlig publicering. Inga automatiska main→site uppdateringar nu. Vid valt A: först visa Settings > Pages (source branch/folder, visibility, custom domain, HTTPS), endast läsning, inte Save. Om source är docs eller annat etablerat: ändra inte dess inställning; föreslå isolerad avgränsad katalog först efter godkännande, granska befintlig tree/deploy-scope. Om B: tomt separat repo och minimal filöverföring först efter explicit ownerbeslut, ingen fork/import. För A/B inga lösenord, auth i JS, länkhemlighet eller robots som åtkomstskydd; hela sajten ska behandlas som publik.

Om C: separat owner beslut om prenumeration, billing (inklusive Actions/artefakter), resource identity, invite-only-roll, åtkomst/retention och rollback. Tilltänkt roll pm035-reviewer, all route wildcard som default deny, ingen navigationFallback eller publik kund-/api-route; endast tilltänkta built-in authvägar efter providergranskning. Förslaget är inte en serverkonfiguration eller bevis att regler träffar alla URL:er. Verifiera root och alla 20 direkta paths, alternativa default host/staging URL:er, anonym, autentiserad ej inbjuden, inbjuden, utloggad och återkallad, MIME .mjs, cache, CSP/security headers, HTTPS, 404/ingen fallback, exact bytes, rollback och faktisk browser/AT. Ingen kundidentitet/inloggningslösning från produkt kopplas in. Ingen ny host eller automatiserad deploy här.

## Domänstrategi (förslag, ej DNS-fakta)

- `skogssikt.se` reserveras för framtida offentlig produkt; ingen ändring av apex, www, MX/TXT eller befintliga tjänster.
- `demo.skogssikt.se` eventuell uttryckligen publik syntetisk projektdemo, först efter rättighets- och termsgranskning.
- `dev.skogssikt.se` eventuell skyddad ägarportal; `beta.skogssikt.se` framtida separat kvalificerad beta. Båda endast namnföreslagna.
- Första hosttest på tilldelad provideradress, ej domänbyte. Om senare custom domain: kontrollera registrar/DNS/verification, TLS, alternativa origin-URL:er, säker bortkoppling och dangling-DNS-risk. Ägaren godkänner konkreta ändringar separat. Inga DNS-instruktioner att lägga in ännu.

## Verifiering och fortsatt ordning

64 ärvda kod-/test-/preflightblobbar matchade main; 178 Node + 10 offline-delivery Python + 9 hosting-layout Python = 197/197 PASS lokalt igen efter #2456. Båda lokala leveransfilernas in-memory plan 20/28/233667, HOLD; inte export eller publicerad release. Testkommandon enligt [023](PM_035_HOSTING_LAYOUT_20261226.md). GitHub Pages metadata och historiskt run lästa separat, ej live browser eller auth. Ingen ny verifieringsstatus för privata beta/browser i denna dokumentations-PR. Källstatus/dataoverview bedömda, ej ändrade.

Nästa konkreta ägarval: A (befintlig Pages, offentlig syntetisk demo först efter separat publiceringsklarering) eller C (privat ägarportal, rekommenderad utifrån tidigare krav). Vid A: läs Settings > Pages och återkoppla source/visibility utan att spara; vid C: endast separat read-only översikt av befintlig Azure-resurs/prenumeration och Free-plan/rollkostnad före beslut. B endast om A:s befintliga publiceringsgräns inte kan hållas. Ingen ny repo, kopiering, DNS, hosting, Actions-dispatch, produktdata, behörighet, kostnad eller release beviljad genom denna PR. Åtta hostinggranskningsområden fortsatt NOT_VERIFIED, privat beta och faktiska browsergrindar separata. Ägargranskning, ingen auto-merge.

Omprövning före PR: #2457 merged under arbetet; compare visar endast separat Skogsstyrelsen acquisition-options-dokument ändrat; övriga blobbar oförändrade. Bas uppdaterad till `6414ded01616388f047045c3c60139b46e919fcf`, inga tidigare dokumentändringar skrivs över.

Preflight 2026-12-26T19:27:44Z: 24 observerade öppna, HOLD #2458 aktivt dokumentationsöverlapp; nio äldre handover-only REVIEW. Kandidatbranch bevaras, ingen PR förrän #2458 merged och ny preflight. AI-review-inbox: inga öppna [AI-REVIEW] bland 42 observerade issue-/PR-rader, tidigare incoming-fil + README, ingen relevant blockerare identifierad.
