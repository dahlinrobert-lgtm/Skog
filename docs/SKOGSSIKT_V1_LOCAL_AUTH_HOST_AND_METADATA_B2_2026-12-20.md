# Skogssikt v1 – B2 hostobservation och image-metadata

2026-12-20. **HOLD.** Efter merge [#2012](https://github.com/dahlinrobert-lgtm/Skog/pull/2012)
(`596711dd719b19196e39cc7c2b4ac58bbc66bc3c`) och
[#2014](https://github.com/dahlinrobert-lgtm/Skog/pull/2014)
(`be19e4171fac5cf1b9465bc03368f96e56d7cab0`).
[UI CI](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50657761452)
och [probe](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50657761491)
på #2014 merge-SHA success. Fortsätt enligt
[B1](SKOGSSIKT_V1_LOCAL_AUTH_STACK_PREPARATION_2026-12-20.md).
Ingen hostremote, installation, runtime-/WSL-start, registryrequest eller
Supabase-/Azure-åtgärd i B2-förberedelsen.

## 1. Ägarstyrd read-only hostrapport

Föreslagen plats: Roberts tidigare valda privata Windowsdator. Historiskt
16 logiska processorer, cirka 31,7 GiB RAM, hypervisor true, WSL ej installerat;
det är inte aktuella bevis. Följande manuella avläsning föreslås efter
ägargodkännande, en gång, högst 5 minuter, ingen admin eller nedladdning:

1. Inställningar → System → Om: läs endast Windows edition, version/build
   och systemtyp (x64/ARM64). Ingen kopia av datornamn, produkt-ID, enhets-ID.
2. Aktivitetshanteraren → Prestanda → CPU: logiska processorer, Virtualisering
   (aktiverad/inaktiverad/okänd). Minne: total och tillgänglig, enhet.
   Om fälten saknas: okänd, ingen BIOS-/UEFI-ändring.
3. Utforskaren → Den här datorn: tillgängligt utrymme på den avsedda
   lokala testdisken; ange endast kapacitet i GiB, ingen sökväg.
   Runtime-/image-disk och arbetsdisk måste senare bindas till samma budget
   eller separat verifierad kapacitet. Skapa ingen katalog.
4. Inställningar → Appar → Installerade appar: endast om Docker Desktop
   och WSL framgår samt visade versioner. Kör inte apparna, installera inte
   från Store, ändra inte Windows-funktioner. Listan kan missa komponenter;
   saknat eller ej uppenbart = okänt, aldrig bevis på runtime readiness.
   Eventuell separat `wsl --version` kontroll först efter separat ägarstyrt
   beslut, och endast befintligt verktyg; avbryt på install/update-prompt.
5. Ägaren anger ja/nej/okänt för privat host (inte arbetsgivarens maskin,
   VPN eller konto), och om avsedd testplats är separat. Ingen sökning efter
   secrets/projekt/data. Isolering, frånvaro av befintlig projektbindning och
   faktisk Linux-runtime-readiness förblir okända tills separat bevis.

Rapportera endast tabellraderna nedan i privat dialog, aldrig råa
skärmbilder/terminaldump eller identifierare till publikt repo.

| Fält | Svar |
| --- | --- |
| Privat dator / ej arbetsgivarstyrd | ja/nej/okänt |
| Windows edition, version/build | värden/okänt |
| Systemtyp | x64/ARM64/okänt |
| Logiska CPU | antal/okänt |
| RAM totalt / tillgängligt | GiB/okänt |
| Ledigt utrymme på avsedd testdisk | GiB/okänt |
| Virtualisering enligt Aktivitetshanteraren | ja/nej/okänt |
| Docker Desktop synlig/version | ja/nej/okänt + version |
| WSL synlig/version | ja/nej/okänt + version |
| Avsedd separat lokal testplats | ja/nej/okänt |

Konvertera GiB till MiB genom 1024, avrunda konservativt ner. Om Windows
visar GB utan verifierad enhet, använd konservativ decimal GB till MiB
eller lämna okänt. För maskinläsbar B1-rapport: x64 → x86_64, ARM64 → arm64;
okänt → null. Endast faktisk observation, inga antaganden om runtime,
workdir, projektbindning eller nätverksgranskning. [B1-reduceraren](../skogskoll/tests/fixtures/local-auth-host-fit.mjs)
är oförändrad och returnerar alltid HOLD. Datorns kapacitet kan vara
tillräcklig även när miljön fortfarande är blockerad av okänd/missing runtime.

### Support och licens – blocker, ej ett installationsbeslut

[Docker Windows-krav](https://docs.docker.com/desktop/setup/install/windows-install/)
kontrollerade 2026-12-20: x86_64 WSL2-profil anger WSL 2.1.5+,
SLAT/BIOS-virtualisering, Windowsbuild och angivna editioner samt
Windows Server service. Samtidigt anges att Home kan köra Linux-containrar
men Home finns inte i den aktuella listan över stödda editioner för profilen.
Därför räcker inte den historiska Home-uppgiften för att fastställa support.
Fastställ exakt aktuell edition/build och support för vald runtime-version;
ingen Windows-uppgradering eller kringgång planeras. Om stödet inte kan
verifieras: HOLD, utvärdera separat granskad Linux-host/annan runtime
utan automatisk fallback. [Microsoft WSL](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)
och [Docker Desktop-licens](https://docs.docker.com/subscription-billing/desktop-license/)
kontrollerade: personlig användning och vissa småföretag har fria villkor,
men Skogssikts faktiska användning, aktuella licensvillkor, eventuella
avgifter och stöd kräver ägarbedömning. Ingen betalning/registrering/avtalsacceptans.

## 2. Dokumentär OCI-metadata – plan, ännu inga registryanrop

Exakt samma fyra kandidater enligt B1 (docker.io/envoyproxy/envoy:v1.39.6,
docker.io/supabase/gotrue:v2.199.0, docker.io/postgrest/postgrest:v14.18,
docker.io/supabase/postgres:17.6.1.136). Föreslagen separat godkännandegrind:
endast offentlig OCI registry-metadata för dessa fyra taggar. Tillåt
för varje referens ett tag-manifest/index GET, vid index ett exakt
linux/amd64 child-manifest GET och ett exakt config-blob GET. Inga lager,
paket, binärer, image pulls eller credentials från ägaren. Eventuell
anonym registry-tokenväxling och redirect-hostar måste vara explicit
granskade separat innan anrop; annars stopp. Max 12 innehållsanrop,
max 1 MiB per svar, max 12 MiB mottagna metadata, föreslagen 20 s/anrop
och 5 min totalt, ingen retry/fallback/pagination, inga okända hosts.
Dessa är ännu ej godkända gränser eller implementerad transport.

En framtida granskare sparar exakt UTF-8 bytes + content-type/size och
digest-header i privat granskningsunderlag. Verifiera SHA-256 över råa
bytes (inte omserialiserad JSON), exakt child-descriptor, config-descriptor
och platform (linux/amd64; inga variantantaganden), rootfs diff-ID-antal
och tillåtna layer descriptors. Avvisa främmande/external URLs, embedded
descriptor-data, saknade/ambigua pinnar, annan media/arkitektur, fel längd
eller digest. För direkt manifest bekräftar config plattform. Se
[OCI distribution-spec](https://github.com/opencontainers/distribution-spec/blob/main/spec.md),
[image index](https://github.com/opencontainers/image-spec/blob/main/image-index.md),
[manifest](https://github.com/opencontainers/image-spec/blob/main/manifest.md).
Ingen ny registryåtkomst i denna PR.

Ny [ren metadata-checker](../skogskoll/tests/fixtures/local-auth-image-metadata.mjs)
testar strukturell konsistens för redan tillhandahållna bytes: exakt fyra
referenser, SHA-256-bindning root/child/config, storlek, typ, plattform och
konservativ summering av manifestens storlekar. Summerar utan deduplicering
mellan avbilder, högst 128 layers per image och 8 GiB totalt descriptor-
annonserad layerstorlek. Detta är inte ett proof av uppackad diskåtgång,
överförd trafik, lagerbytes, taggursprung, registry-identitet, signatur,
licens, CVE eller SBOM. JSON-parsningen är inte en full OCI-schema-/
duplicate-key-auditor; kräver separat strikt råmetadata-/provenancegranskning
före användning mot verklig källa. Inga network/filesystem calls i checkern.
Tio syntetiska testmetoder PASS lokalt; output alltid HOLD och
executionAuthorized=false. Inget faktiskt digest är nytt eller verifierat.

## 3. Preliminär resurs- och kostnadsgrind

| Budget | Förslag |
| --- | --- |
| Komprimerade lager (annonserad summa för fyra) | max 8 GiB |
| Hostens fria RAM/disk | B1 12 GiB/80 GiB |
| Stackens RAM/CPU | max 8 GiB/4 CPU |
| Senare engångsrehearsal inkl cleanup | max 20 minuter |
| Ny kostnad | 0 SEK utan nytt ägarbeslut |

Planera separat exakt uppackad och peak diskbudget inklusive runtime/VM,
temporära lager, fyra image config, app/SDK/browser-fixture, DB/WAL,
begränsade loggar och cleanup-marginal; ej verifierat från descriptorstorlek.
Ingen extern tjänsteavgift, cloudresurs eller abonnemang godkänns här.
Eventuell acquisition först efter separat budget, digest- och provenancereview,
verifierat runtime-stöd/licens, explicit host och ägarbeslut.
Inget installerat/aktiverat, ingen faktisk container eller SQL.

## 4. Nästa beslut

B2 är förberedd men inte verifierad. Begär först Robert att bekräfta privat
host och godkänna den enda lokala read-only manuella kapacitetskontrollen.
Rapportera endast tabellen. Därefter bedöm faktiskt host-fit, support,
runtime och budget. Parallell fortsatt dokumentär design kan göras, men
registry-metadataåtkomst, förvärv, installation, start och faktisk Auth-
testning kräver separata avgränsade beslut. B3 minimal bundle/Pg17/PostGIS
och appens lokala endpoint/asset-closure fortsatt blockerad. A01–A04 0/4,
F01–F05+C01 0/6, browser 0/8, kundrelease HOLD.

## 2026-12-24 – SEC-C3 / B2 rå JSON-grind (offline, HOLD)

Arbets-ID SEC-V1-C3-B2-RAW-METADATA-001. B2:s uttryckligen dokumenterade lucka (JSON.parse förlorar dubbla nycklar) avgränsas innan någon verklig OCI-metadata tas emot. Befintlig `local-auth-image-metadata.mjs` behåller hash-/storleksbindning och descriptor-/plattform-/budgetkontroller. Ny lokal scanner kontrollerar råa JSON-medlemsnamn per objekt, även escape-ekvivalenta nycklar och nästlade objekt i arrayer, innan JSON.parse som fortsatt ensam är JSON-grammatikauktoritet. Strikt UTF-8, BOM avvisas, max 64 nivåer inklusive rot (konservativt lokalt testkontrakt, inte OCI-specgräns); befintlig 1 MiB per dokument kvar. Fasta felkoder, ingen rånyckel eller råmetadata returneras. Samma namn i olika objekt, escapes och legitim whitespace förblir tillåtna. Inga nya beroenden, nätverks- eller filanrop i checkern.

Sex tillagda testmetoder i befintlig `local-auth-image-metadata.test.mjs`. Råa negativa bytes binds om med korrekta SHA-256/size i hela syntetiska descriptor-kedjan vid root/index, child, config och direktmanifest; inte bara gamla digest-fel. Testar även scope-separation (samma namn i olika objekt tillåts), UTF-8/BOM/ogiltig grammatik, exakt 64/65 nivåer (objekt och array), aggregate HOLD utan rånamn. Node 24.24.0: original 10 metadata + 8 host-fit = 18/18; kandidat 16 + 8 = 24/24, båda .mjs syntax PASS. Tre temporära lokala kontrollmutationer (utelämnad duplicate-grind, max 65, BOM tyst borttagen) upptäcktes; återställd kandidat 24/24. Första lokala host-fit-testförsöket saknade den dokumentära JSON-fixturen i kopian; därefter hämtades exakt blob och original/kandidat kördes om utan kodändring i host-fit.

Detta minskar en parser-risk men är fortfarande inte full OCI-schemaaudit, strikt validering av alla externa descriptors, signatur/provenance, registryidentitet, CVE-/licens-/SBOM- eller layerbytesbevis. Ingen faktisk image pin, metadata-GET, tokenväxling, runtime, installation, hostobservation eller Auth/SQL. Alla output- och releasegrindar kvarstår HOLD. Nästa beslut: en gång, högst 5 minuter, manuell read-only värdtabell enligt §1 efter uttryckligt besked från Robert; ingen admin, inga kommandon, inga bilder/råloggar, ingen installation/start. Separat metadata-GO (max 12 innehållsanrop enligt §2 först när transport/redirect/token-scope är granskat och godkänt) efter hostbedömning. B3/B4/B5/B6/B7 fortsatt blockerade.

## 2026-12-24 – #2216 ordinarie CI verifierad; B2-värdobservation ännu inte genomförd

Se [säkerhetsgranskning §13](SKOGSSIKT_SECURITY_REVIEW.md), arbets-ID SEC-V1-C3-B2-HOST-OBS-001. PR/main UI 51657456096/51658300579 båda success, 204/204 Node, sex nya metadata-testfall 88–93 ok, exakta checkout/test-/checker-/workflowblobbar lika; source probe båda success. C3.1 offline verifierad. Begär separat ägarbeslut för §1:s enstaka manuella rapport, endast privat dialog, högst 5 minuter, ingen admin eller kommandon, ingen appstart/installation, extern åtkomst eller identifierare. Värden saknas fortfarande; ingen runtime-, nätverks-/isolering-, licens- eller kapacitetsattest. Övriga B2/B3/B4/B5/B6/B7 och C4 kvar HOLD. Ingen registry-GET, inga nya imagepinnar eller faktisk Auth.

## 2026-12-24 – SEC-C3/B2 avgränsad syntetisk kvittogrind

SEC-V1-C3-B2-METADATA-RECEIPTS-001, [säkerhetsgranskning §14](SKOGSSIKT_SECURITY_REVIEW.md). Robert är på jobbdator; godkänd manuella värdrapport uppskjuten till privat dator. Ingen lokal avläsning eller installation. Offline `checkMetadataReceipts` binder exakt fyra referensers kanoniska logiska root/vid behov linux/amd64 child/config-följd (8–12 poster) till rå metadata/digests, typ/size och befintlig metadata-checker. GET/200, identity, ingen credential/redirect enligt syntetiska påståenden, max 1 MiB/post, 12 MiB totalt, max 20 s/post och 300 s från noll, ej överlappande tider; inga URLs/hosts, token, nätverk/fil/klocka i checkern. Sju nya testmetoder: 24/24 original, 31/31 kandidat inklusive host-fit, syntax PASS och tre mutationer upptäckta, återställd 31/31. Resultat är endast struktur/kvittokonsistens, inte faktisk transport-/TLS-/provenance-/layerbytes-/hostbevis, alltid release HOLD. Inga verkliga imagepinnar eller registry-GET; anonym token/redirect kräver separat dokumentär granskning och därefter separat ägarbeslut innan extern åtkomst. Tidigare B2-gränser kvar, B3/B4/B5/B6/B7/C4 HOLD.

## 2026-12-24 – #2224 CI och syntetisk origin-/challenge-plan

SEC-V1-C3-B2-ORIGIN-PLAN-001, [säkerhetsgranskning §15](SKOGSSIKT_SECURITY_REVIEW.md). PR/main UI 51665999747/51666882787 success, 211/211 Node, sju nya kvittotester 94–100 ok, checkout-/workflow-/checker-/testblobbar lika enligt §15; source probe båda success. Ny ren `checkSyntheticRegistryRoutePlan` återanvänder kvittokedjan och binder exakt service/steg/target/digest till kanoniska raw URL-strängar med påhittade .invalid-origin; enbart root/platform/config, GET/ingen credential eller redirect. Strukturerat syntetiskt challenge-intent (max 1/service, max 4) med exakt fiktiv realm/audience och repository pull-only scope, inga tokenfält/credentialed receipts. Sju nya testmetoder, 31/31 original och 38/38 kandidat inklusive host-fit, syntax PASS och tre guard-mutationer upptäckta, återställd 38/38. Detta är inte verklig HTTP-, origin-, TLS-/DNS-, rå challenge-, token-, provenance- eller signaturverifiering, alla auth/token/release/runtimeflaggar kvar falska/HOLD. Ingen live registry/datorinspektion, inga verkliga endpointval, ingen kostnad. Nästa: CI-evidens och separat dokumentär transport-/provenance-/licensgranskning, privat värdrapport uppskjuten; verklig åtkomst eller installation kräver separat beslut.


## 2026-12-24 – #2226 CI och avgränsad upstream-källgranskning, HOLD

Arbets-ID SEC-V1-C3-B2-UPSTREAM-PROVENANCE-001. [Säkerhetsgranskning §16](SKOGSSIKT_SECURITY_REVIEW.md) binder #2226:s faktiska PR/main checkouter, fyra ordinarie UI/source-jobbloggar, checker/test/workflowblobbar, 218/218 Node och de sju nya testfallen 101–107. Ingen faktisk origin-, transport- eller tokenverifiering.

### Källprovenance (endast offentlig GitHub-text och Git-metadata)

B1:s fast pinade [taggobjekt](https://api.github.com/repos/supabase/supabase/git/tags/2f8824215af42686d6138e24c123eb2577b04d44) anger taggen self-hosted/v0.8.6 och pekar exakt på [commit](https://github.com/supabase/supabase/commit/d65dacdb74d173f73839c98c09d74ddcc88a6502) `d65dacdb74d173f73839c98c09d74ddcc88a6502`. GitHub API anger taggobjekt verification.verified=false/reason=unsigned, commit true/valid; de är separata uppgifter, ingen oberoende kryptografisk signer-/publishergranskning. Försök att läsa den slash-innehållande aktuella tagg-refen via connector avvisades (400); här påstås endast verifiering av den tidigare pinade taggobjekt→commit-kedjan, inte aktuell muterbar ref. [Compose](https://github.com/supabase/supabase/blob/d65dacdb74d173f73839c98c09d74ddcc88a6502/docker/docker-compose.yml) blob `fea4829e6626088bab017816a4f11614ebe89573` återverifierad. [Upstream LICENSE](https://github.com/supabase/supabase/blob/d65dacdb74d173f73839c98c09d74ddcc88a6502/LICENSE) blob `49ea124025275674563eeff03af0f653ca49fdc0` anger Apache-2.0 för källrepot, inte dess samtliga images. Kandidatmanifestet `5272c380ebe8f4d59510bd56886a48baf96f1529` har exakt fyra matchande service/image-par, samtliga digest null. Full Compose har elva deklarerade image-rader; inget bevis för minimal transitive closure. Ingen ändring av kandidat, inga nya pinnar.

| Kandidat, exakt image-tag | Observerad kandidat-källtagg och commit (GitHub direkt ref) | GitHub commit verification | Fast käll-LICENSE, ej image-licens |
| --- | --- | --- | --- |
| envoyproxy/envoy:v1.39.6 | [envoyproxy/envoy v1.39.6](https://github.com/envoyproxy/envoy/tree/aacd0340210b536e99ec44ebe59ab9d16b259552) → `aacd0340210b536e99ec44ebe59ab9d16b259552` | false/unsigned | [Apache-2.0](https://github.com/envoyproxy/envoy/blob/aacd0340210b536e99ec44ebe59ab9d16b259552/LICENSE), blob `d645695673349e3947e8e5ae42332d0ac3164cd7`; [NOTICE](https://github.com/envoyproxy/envoy/blob/aacd0340210b536e99ec44ebe59ab9d16b259552/NOTICE) `8604a8bbd60d0536ecaa6b59b7e30bed31e7ae22` |
| supabase/gotrue:v2.199.0 | [supabase/auth v2.199.0](https://github.com/supabase/auth/tree/0725a1d90cd9fbbb2a26f3baf18afd400a436f66) → `0725a1d90cd9fbbb2a26f3baf18afd400a436f66` | true/valid | [MIT](https://github.com/supabase/auth/blob/0725a1d90cd9fbbb2a26f3baf18afd400a436f66/LICENSE), blob `56e5196da51c5c380aaf322bba4bc853e8b68805` |
| postgrest/postgrest:v14.18 | [PostgREST/postgrest v14.18](https://github.com/PostgREST/postgrest/tree/6fafa601d13b15f9875e3a70e733ddd6f38f633e) → `6fafa601d13b15f9875e3a70e733ddd6f38f633e` | true/valid | [MIT-text](https://github.com/PostgREST/postgrest/blob/6fafa601d13b15f9875e3a70e733ddd6f38f633e/LICENSE), blob `4d0857d5407b87c6528f79dbe17d611683c5cb53` |
| supabase/postgres:17.6.1.136 | supabase/postgres, direkta refs/tags/17.6.1.136 respektive refs/tags/v17.6.1.136 gav 404; exakt källcommit okänd | okänd | okänd för denna version; ingen fallback eller slutsats om frånvarande tagg/release i alla källor |

Tre tagg-refs pekade direkt på commit, inte annoterade taggobjekt; signerad commit är inte signerad tagg eller OCI-attest. Matchande versionssträngar är bara kandidatkällor, inte bevis att images är byggda från dem. Ingen image-byggkonfiguration/SBOM/dependency-license closure, PostGIS-extensionversion, eller faktisk artifactidentifiering verifierad. Källlicenstexter är observationer, inte juridiskt besked, kommersiell licensacceptans eller image-/runtime-licensgodkännande.

**Lokal kontroll:** Python `-B` beräknade Git blob SHA-1 (header + exakt returnerade UTF-8 bytes) för Compose, fyra LICENSE-texter (upstream och tre kandidater), Envoy NOTICE och kandidatmanifest, 7/7 match. Enkel begränsad läsning av service/image-rader i just den hashbundna Compose-filen (inte full YAML-parser) matchade 4/4 service/tagg; 11 image-rader totalt, 0/4 digestpinnar, tagSignatureVerified=false, provenanceVerified=false. Ingen kodändring eller ny CI-dispatch.

### Återstående verifieringskrav före acquisition (alla HOLD)

| Grind | Krav / aktuellt resultat |
| --- | --- |
| Källversion | 3/4 kandidatkälltaggar observerade; DB-versionens source commit + build/release mapping saknas; styrk med exakt publisher-underlag, inte annan version. |
| Transport | Dokumentär granskning av verklig registry/token-origin, TLS, DNS, HTTP-challenge, exakt en-repo pull scope och redirects/stop; särskild ägarbeslutad allowlist, tids-/anrops-/bytebudget inklusive nekade requests/token/redirect. Syntetiska receipts bevisar inget om verkliga hostar. Inga liveanrop ännu. |
| Digest och plattform | 0/4 verkliga root/child/config pins; separat godkänd metadata-only plan enligt §2, ingen layer-fetch. Kräv återläsning av exakta bytes och digest-kedja, aldrig implicit tag resolution/start. |
| Artifact-provenance och licens | 0/4 verifierade image→build→source bindningar. Kräv exakt digest-bunden producent-/build-provenance och granskad identitet/signaturpolicy, exakt digest-bunden SBOM och dependency-/notice-/licensöversyn inkl. basimage och DB extensions; skild CVE-bedömning, aktuella sårbarhetsdata och ägaracceptans av kvarstående risker. Om bevis saknas, HOLD, ingen tyst dispens. |
| Kapacitet | Descriptorstorlekar är inte uppackad eller peak disk. Före acquisition krävs konservativ separat verifiering av runtime/VM/arbetsdisk, image unpack/staging, app/SDK/browser-fixture, DB/WAL, loggar och cleanup-marginal; fortfarande ingen aktuell värdrapport, faktisk budget eller runtime-licens/support. Förslagen 8 GiB annonserad layerstorlek, 80 GiB fri disk, 12 GiB fri RAM och max 20 minuter senare rehearsal är inte mätningar eller körmandat. |

Nästa: dokumentär verklig transportgrind och DB-källkoppling, därefter separat ägarstyrd metadata-only beslutspunkt först efter hostbedömning. Robert arbetar från jobbdator; tidigare godkänd manuell värdrapport väntar till privat dator. Ingen hostobservation, faktisk registry-GET/token/redirect, image/tag acquisition, runtime-start/installation, betalning, SQL/Auth eller kunddata. B3/B4/B5/B6/B7/C4 och kundrelease fortsatt HOLD.
