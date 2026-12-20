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
