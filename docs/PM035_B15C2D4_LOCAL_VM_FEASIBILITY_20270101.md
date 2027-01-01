# PM-035 B15c.2a-D4 – dokumentär lokal VM-bedömning och väg mot beta

Bas `d0ba9725f9ef428e158fcfd6584f59302e217d1f`; [#2844](https://github.com/dahlinrobert-lgtm/Skog/pull/2844) verifierad mergad. Ägaren godkände D3 alternativ B (planera lokal gäst), med uttryckligt separat godkännande för installation eller tillkommande kostnad. **DOCUMENTARY_CANDIDATE / ACTUAL_HOLD / NOT_RUN**. Ingen produkt installerad, aktiverad, nedladdad, provisionerad eller konfigurerad; inga nya molnresurser, säkerhetsändringar, konton eller licensköp. Endast offentliga produktdokument och repo, ingen faktisk åtkomst till ägardator.

## 1. Historisk underlagskontroll, inte aktuell hostattest

[Windowsinventering 16–17 dec](PRIVATE_PROPERTY_PILOT_WINDOWS_INVENTORY_20261216.md), [readiness](PRIVATE_PROPERTY_PILOT_RESOURCE_AND_READINESS_20261216.md) och [F1R 19 dec](SKOGSSIKT_F1R_A10B_PROVENANCE_CLOSURE_20261219.md) lästa från samma main: tidigare ägarrapporterad Home/x64, aktiv hypervisor, VirtualMachinePlatform enabled, resurskapacitet preliminärt god och då ingen lokal VM; värden är historiska och används inte som aktuell hård gräns. Negativa CPU-flaggor i aktiv hypervisormiljö utesluter inte hårdvarustöd. [B15c.2a.1](PM035_B15C2_LOCAL_HOST_PREFLIGHT_20270101.md) senare WSL systemfil PRESENT, användarregistrering NOT_OBSERVED; inte uttömmande. Aktuell OS-support, installerade verktyg, WHP (Windows Hypervisor Platform), effektiv säkerhetskonfiguration, ledig resurstillgång, dedikerad osynkad lagring och rättigheter okända. Inga nya privata hostvärden publiceras.

## 2. Produktalternativ (offentlig dokumentation, läst 2027-01-01)

| Kandidat | Dokumentärt stöd och begränsning | Disposition |
|---|---|---|
| Oracle VirtualBox 7.2 baspaket | [Host/guest-arkitektur](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Introduction.html), [installationsplattformar](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/installation.html): x64 Windows och x64 Linux gäst. [Hyper-V-samverkan](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/AdvancedTopics.html) förutsätter aktiv WHP och kan ge prestandaförlust. [Baspaketets GPLv3](https://www.oracle.com/virtualization/technologies/vm/downloads/virtualbox-downloads.html); [styrgränssnitt](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/vboxmanage.html) ger explicit guest-kontroll, inte bevis om säkerhet. | **Första dokumentära kandidat**, baspaket utan Extension Pack, integrationstillägg eller delade resurser. Exakt version, aktuell Home/build/WHP-kompatibilitet, drivrutiner, signaturer och risker ej kvalificerade. Inga säkerhetsfunktioner får stängas av för kompatibilitet. |
| VMware Workstation Pro | [Officiell FAQ](https://www.vmware.com/docs/desktop-hypervisor-faqs) anger fri användning även kommersiellt/utbildning/personligt. Lokal desktop-hypervisor; exakt host/build/WHP-stöd, effektiv isolering, administrativt gränssnitt och licensvillkor för vald version fortfarande att verifiera. | Reserv för separat dokumentär jämförelse om första kandidaten faller; ingen automatisk fallback eller installation. |
| Microsoft Hyper-V / Windows Sandbox | [Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/get-started/Install-Hyper-V) och [Sandbox](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/) stöds inte på Home som fulla produktalternativ. Aktiv hypervisor är inte liktydig med installerad full Hyper-V. | Ej vald; ingen Windowsuppgradering eller feature-aktivering beställd. |
| WSL2 | [Microsoft FAQ](https://learn.microsoft.com/en-us/windows/wsl/faq): virtualiserad, hanterad hostintegration; den tidigare WSL-indikatorn bevisar inte fungerande distribution eller E/W/S/A-gräns. | Ej vald för självständig testgäst, ingen aktivering. |
| Cloud Shell / GitHub runner | [D2](PM035_B15C2D2_CLOUD_SHELL_REVIEW_20270101.md) och tidigare host-HOLD kvar. | Ej workaround; inga molnresurser. |

Förslag på guestfamilj: [Debian 13 stable](https://www.debian.org/releases/) med [signerade image-checksummor](https://www.debian.org/CD/verify). [Linux cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) ger möjliga memory/swap/pids/cpu-kontroller; kräver effektiv skyddad hierarki, medlemskap och faktisk kontrollbevisning. Ingen ISO, patch, runtime, browser eller paketversion pinnad eller hämtad; identitet, signaturkedja, säkerhetsstöd, SBOM/beroenden, användnings- och distributionsrättigheter är senare separata beslut. Dokumentär nominering är inte produktinköpsbeslut.

Kostnad: dokumenterat basprogram utan licensavgift är en möjlighet, inte 0 kr totalgaranti; Extension Pack separat licensierad och ingår inte. Ingen betald support, extra lagring, Windowsuppgradering eller moln-SKU ingår. Lokal el, tid, disk och eventuell anskaffnings-/underhållskostnad måste uppskattas innan setup. Ingen ny kostnad initierad; faktisk kostnad/usage ej mätt. Gräns för tillkommande utlägg fortfarande 0 kr utan separat godkännande.

## 3. Kapacitetsillustration och read-only nästa grind

Illustration för feasibility (inte installerad maskin, nominell budget eller hård W/S/A-gräns): 4 vCPU, 6 GiB guest RAM, upp till 32 GiB virtuell disk. Utöver guest behövs hostreserv, image, verifierat staging/scratch, metadata, eventuell snapshot/overlay och separat A-utrymme. Historiskt rapporterad kapacitet ger ingen aktuell garanti om ledighet, hostpaging, samlad diskgräns eller prestanda. Inga exakta försöksbudgetar valda.

**D4.1 föreslagen separat ägargrind:** högst fem minuter, ordinarie redan tillgänglig Windows-UI (Inställningar/Om, Aktivitetshanteraren och vid behov Explorer/Den här datorn, endast översikter; Systeminformation om redan tillgänglig utan elevation). Inga kommandon, programinstallationer, hämtningar, feature-/BIOS-/policy-/säkerhetsändringar, VM-start, extern nätåtkomst eller konto-/filinventering. Ägaren rapporterar endast följande observerade kategorier, ej bild, namn, serienummer, path eller rådump:
- edition HOME / OTHER / UNKNOWN och arkitektur X64 / ARM64 / OTHER / UNKNOWN.
- virtualisering enligt Aktivitetshanteraren ENABLED / DISABLED / UNKNOWN och aktiv hypervisor enligt befintligt OS-indikatorfält PRESENT / NOT_OBSERVED / UNKNOWN (negativ indikator är inte uttömmande).
- ledigt RAM AT_LEAST_12_GIB / BELOW / UNKNOWN, och ledig fysiskt lokal fast lagring AT_LEAST_80_GIB / BELOW / UNKNOWN, endast om ägaren kan identifiera sådan utan att bläddra bland filer. Screeningillustration, inte tekniskt budgetgodkännande.
- befintlig lokal VM/virtualiseringslösning YES / NO / UNKNOWN enligt egen kännedom; privat osynkad/icke-delad avsedd lagring YES / NO / UNKNOWN, ingen katalog skapas eller kontrolleras här.
- lämna UNKNOWN om data inte direkt syns eller uppgiften är osäker. WHP/exakt aktuell OS-build, effektiv VBS/hostsecurity och installerad versions-/proveniensgranskning kräver separat exakt, ändringsfri scope senare; inget behov att öppna featurepanelen eller agera som admin.

Vid ofullständig/motsägande eller otillräcklig screening: HOLD, ingen automatisk probe eller installation. Positiv screening tillåter endast nästa dokumentära exakta kompatibilitets-/setupförslag, inte anskaffning eller exekvering.

## 4. D3-kontrollmatris – alla faktiska grindar HOLD

| Gate | Möjlig kontrollmekanism | Kvarvarande oberoende bevis |
|---|---|---|
| R01 | E-outer värd, avgränsad gästlivscykel; skyddad E-inner | Separata identiteter, behörighet, exakta versioner och attestkedja; skydda E mot W. |
| R02 | Gäst-cgroup v2 och pre-bootstrap admission | Effektivt medlemskap över alla browser-/hjälpprocesser/trådar, inga lämningar/migrationer/escape. |
| R03 | Guest memory.max och dedikerad VM-minnesram | Aggregat inkl cache, relevanta hostkostnader och övergränsvittne; VM-RAM är inte ensamt W-tak. |
| R04 | Guest memory.swap.max och kontroll av övrig paging | Host paging/zswap och effektiv policy; om ingen säker mekanism, HOLD (ingen ändring av host security). |
| R05 | Guest pids.max räknar tasks/trådar | Aggregerad admission, inga externa descendants eller migration; gräns och avvisningsvittne. |
| R06 | cpu.max och E-outer oberoende monotont stopp | Finita CPU/deadlinevärden, reserverad cleanup, watchdog oberoende av W. |
| R07 | Dedikerat virtuellt disk-/scratchkoncept | Faktisk samlad hård kvot inklusive overlay, cache, deleted-open, metadata, handles/FD och hoststaging; diskstorlek ensamt räcker inte. |
| R08 | Separat begränsad E/A, privat exakt-byte överlämning först efter W-stop | Separata kvoter, validerad minimal exportkanal/format, ingen automatiskt monterad okänd gäst-FS, privata receipts/captures. |
| R09 | Yttre gäst-stop/livscykel (VBoxManage dokumenterat poweroff; save state ej cleanup) | Verifiera kill/reap och release av hela W/S/A-resurser, inga kvarvarande handles/routes, avgränsad borttagning på exakt disposable guest. |
| N01 | Ingen ansluten virtuell NIC; ingen NAT/bridge/host-only, shares/clipboard/drag-drop/proxy, exakt virtuell lokal route | Effektiv readback och oberoende all-path default-deny också för hostmediatörer; konfigurationsflaggor räcker inte. [VM settings](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/working-with-vms.html). |
| N02 | Förseglad verifierad bas och runtime, ingen uppdatering under körning | Full trust-, transport-, licens- och custodykedja, exakt bytepin och B3 oförändrad. |
| N03 | E-outer/inner oberoende scoped observation före/under/efter | Noll attribuerad egress även via hostmediatörer, latent trafik/stopp och särskild A-budget; ingen mätning gjord. |

Samtliga 12/12 actual HOLD. Ingen budget från tidigare acquisition mocks återanvänd; historiska Sentinel-mekanismer förblir endast designinspiration. Utan oberoende lösning för framför allt host paging, all-path egress och privat begränsad export får inte browserprovet köras. Inga ytterligare mikrodiagnostiska försök eller säkerhetssänkningar.

## 5. Uppdaterad utvecklingsordning

| Steg | Status / exit |
|---|---|
| B15b / B15c.1 / B15c.3a-R | Käll- och syntetiska kontrakt klara; 50/50 historiska testmetoder, ej återkörda. |
| B15c.2a-D4 | Dokumentär kandidat; D4.1 separat read-only ägargodkännande enligt ovan. |
| B15c.2a-D5 (föreslaget) | Efter trovärdig screening: exakt stödd version, rättigheter, säkerhets- och drivrutinsreview, signerad image/runtime, kostnads- och cleanupplan, oberoende E/W/S/A och saknade bevis. Före varje nedladdning/install/konfig/nytt utlägg separat avgränsat godkännande; ingen förvald setup. |
| B15c.2 | Separat kvalificering av inert syntetisk arbetslast, därefter dedikerad B15-mätadapter/exakta pinnar och separat godkänd faktisk responsiv browsermatris. 0/30 actual, tidigare 0/45 actual oförändrat. |
| [B15c.3b](PM035_B15C3B_RECOGNITION_PROTOCOL_20270101.md) | Kandidatprotokoll, parallellt men kräver ägarbeslut om metod, roller, samtycke, custody, faktisk presentation och rekrytering. 0 deltagare. |
| B15c.4-M | Mistral 004 efter kvalificerade faktiska mobil-/desktop-captures och separat exakt PNG-/modell-/mandat-/kostnadsklarering; ChatGPT oberoende disposition. 003 metod redan genomförd. |
| B15d / B16 | Separat ägarbeslut efter verklig visuell/recognition, font, tillgänglighet, grafiska rättigheter och befintliga beta-/securitygrindar. Ingen release på mock eller AI-review. |

B2b.2/B2b.3/B3/C/D/E, tidigare host-HOLD, PM-036 activation, beta/produktion och [intake #2825](https://github.com/dahlinrobert-lgtm/Skog/issues/2825) oförändrade. Inga ändrade SVG, fixtures, kod, workflows eller faktiska mätningar. Dokumentär verifiering mot aktuell D3, obligatoriska main-filer och historisk hostmetadata samt offentliga primärkällor; 12 gate-ID kontrollerade, inga nya runtime-/kodtester. PR scope endast denna doc och design-handover.


## 6. D4.1 – ägarens returnerade screening (2027-01-01)

Bas `1a90ba57e3c7d31f6d50b870327f4f6938cb93ec`; [#2845](https://github.com/dahlinrobert-lgtm/Skog/pull/2845) verifierad mergad. Ägaren godkände D4.1 och återkom med UI-observationer och egen uppgift om befintlig VM. Endast minimerade kategorier återges; inga bilder, rådump, hårdvaruidentiteter, serienummer, konton, sökvägar eller exakta kapacitetsvärden förs till repot. Svarens faktiska varaktighet och kostnad är inte oberoende mätta. Ingen agentinitierad hostaccess eller ny operation.

| Fält (D4.1) | Ägarrapporterad kategori |
|---|---|
| Edition | HOME |
| Arkitektur | X64 |
| Virtualisering | ENABLED |
| Hypervisor | PRESENT |
| Tillgängligt RAM | AT_LEAST_12_GIB |
| Ledig lokal systemvolym | AT_LEAST_80_GIB |
| Befintlig lokal VM/virtualiseringslösning | NO (egen kännedom, inte uttömmande inventering) |
| Avsedd privat osynkad/icke-delad lagring | UNKNOWN (ägaren kan skapa en mapp, men har ännu inte uttryckligen bekräftat att avsedd lagring är osynkad och icke-delad) |

7/8 kategorier kända. Hårdvaruscreening positiv, ej resurs-/hostattest. Systeminformation visar aktiv hypervisor och rapporterad virtualiseringsbaserad säkerhet; ingen anledning att sänka dessa skydd. WHP, exakt versions-/drivrutinskompatibilitet, faktisk effektiv konfiguration, paging, custody, kostnad och oberoende E/W/S/A-kontroll fortsatt ej kvalificerade. VirtualBox baspaket fortfarande dokumentär kandidat, ej valt för installation; ingen automatisk fallback.

**D4.1 PARTIAL / ACTUAL_HOLD.** Nästa enda komplettering: ägaren bekräftar YES/NO/UNKNOWN om avsedd lokal lagring kan vara privat, osynkad och icke-delad (ingen mapp skapas eller inspekteras, inga paths eller bilder); detta är endast nominering, inte custody-attest. Vid YES kan nästa dokumentära D5-förslag beredas med separat ägarbeslut före varje nedladdning, installation, konfiguration eller tillkommande kostnad. Vid NO/UNKNOWN fortsatt HOLD. Ingen ytterligare hostprobe, molnresurs, programstart eller ändring av säkerhetsinställningar. Tidigare 12/12 faktiska kontrollgrindar HOLD; 0/30 actual browserfall, 0/45 tidigare actual, 0 deltagare. B15c.3b, Mistral 004, B15d/B16 och PM-036 kvar oförändrade. 50/50 tidigare offlinehistoriska, ej återkörda; endast dokumentationsuppdatering och kategorikontroll.
