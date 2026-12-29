# GD9.6e6f.2b.4a.1g – val av kvalificeringsväg för gemensamt Windows-paket (HOLD)

2026-12-29 · INFRA-ONEDRIVE-ACCESS-001. [#2634](https://github.com/dahlinrobert-lgtm/Skog/pull/2634) verifierad mergad. Main `9354de8a32bdd7ea8d994c165e57755d906e1977`. Robert har valt förberedelse A (privat lokal miljö, ingen verklig datakörning). Detta steg väljer rekommenderad **evidensväg**, inte körpaket, toolchain, distribution, granskare, budget eller körmandat. Tre obligatoriska main-filer, AGENTS, regler/backlogg/roadmap/beslut, PR-preflight, inkorg, storage, 4a.1d–f och W0–W6 lästa. 34/34 inherited refs samt två nya exakta 4a.1f pins (36 unika); se nedan. Ingen binär, artifact, logg, privat rapport eller provider-åtkomst i denna etapp.

## 1. Ny konkret observation: rapporter är inte distributionspaket

Den lästa Sentinel-workflowen `.github/workflows/sentinel-reference-eligibility.yml` (pin nedan) har Windows-latest, setup-python@v5 3.12 och checkout@v4. De två upload-artifact-stegen publicerar **report.json** (parallel shard: sentinel-route-2-index) respektive **summary.json** (sentinel-ordinary-summary); båda 7 dagars retention. Download-steget tar sentinel-route-* rapporter för kontroll av vald parallell route. I `scripts/ci_sentinel_windows_route.py` matchas revisions-/digest-/runtime/cohort-kontext och exakt report.json-uppsättning, inte en installerbar PE-release. Ingen binärdistribution i dessa statiskt lästa steg. Detta är inte en full repo-release-census eller observation av faktisk artifact-tillgänglighet.

Den befintliga `scripts/sentinel_reference_laser_windows_guarded_reader_job_composition.c` binder path/reader/Job, fixed 4096 B och compile-time varianter 0–2; det är en fixed fixture, inte en kvalificerad HTTPS/pipe-supervisor. Ordinary, repeat och inventory-varianterna i [4a.1d](SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_20261228.md) är separata byggprofiler. Inget av deras historiska digest-värden får nomineras som ägarens distributionspin. [4a.1e](SKOGSSIKT_GD9_6E6F2B4A1E_SHARED_WINDOWS_SUPERVISOR_20261228.md) är gemensamt kontrakt, inte faktisk Windows-bindning. [4a.1f](SKOGSSIKT_GD9_6E6F2B4A1F_INDEPENDENT_ACCEPTANCE_PLAN_20261229.md) är witness-plan, inte godkännande. Därför räcker inte ännu en grön ordinary run, en compilerhash eller en nedladdad rapport för att stänga B05/B06 eller P01/P06.

## 2. Kvalificeringsvägar (rekommendation, inte ägarval)

| Väg | Återanvändning | Ny faktisk evidens som krävs | Disposition |
| --- | --- | --- | --- |
| A1 återanvänd befintlig native source och gemensam acquisition-seam, utöka integrationen stegvis | Windows guarded path/reader/Job + 4a.1e + source metadata/policy/custody; inga konkurrerande readers | Exact source/build closure, Windows shared supervisor and independently verified package; distribution, normal policy, witness | **Rekommenderad evidensväg**, inget körpaket valt |
| A2 använd tidigare hosted fixture/route-resultat som owner-paket | Historiska fixture observationer | Samtliga B01–B07, faktiskt distributionspaket och shared binding saknas; result JSON är inte PE | REJECT som genväg; historiska resultat bevaras |
| A3 byt runtime eller använd annan färdig Windows-distribution | Kontraktet kan återanvändas, implementation ej likvärdig | Ny full closure, native cancellation/egress/framing/receipt parity och publisher/rights/owner-scope; ingen namngiven godkänd kandidat | HOLD, ingen ny parallell reader |
| B separat privat hosted miljö | Alternativet i 2b.4 | Ny ägarprövning, isolering/identitet/durable private custody och kostnadsplan | HOLD, inte fallback för A |
| C avstå historisk hämtning tills faktisk metod finns | Arkivhistorik och gemensamt arbete bevaras | Ingen ny åtkomst | Tillåten arbetsdisposition vid HOLD, ingen inferens om radering |

A1 innebär inte att historical GCC driver, floating runner, Python, C# eller ett executable är valt. En framtida paketkandidat måste uttryckligen identifiera alla delar som verkligen ingår (native executable, runtime/interpreter om aktuell, supervisors, fixtures, parser och witness), och alla beroenden; externa headers, implicit libs och laddade moduler är inte samma sak. Ingen signeringsnyckel, konto, verifieringscertifikat eller ny tredjepart antas tillgänglig. Inget alternativ får kringgå Restricted/AV/policy eller kräva arbetsdatorn.

## 3. Konkret nästa evidensleverans, med stopp före arbete som behöver mandat

**4a.1g1 – förbered en exakt build/provenance-candidate utan build, installation eller hämtning.** Återanvänd de fem befintliga receptprofilerna som referens men nominera inte deras outputs. Första leveransen är en reviewer-granskningsbar *specifikation* för en minimal shared native package candidate: exakt avgränsad source tree/revision, transitive input roster, dependency/package origin roster, immutable recipe/environment, distribution/publisher proof method och separat reviewer roll. Följande sju outputs är leveranskrav, inte uppmätta bevis. Okänt lämnas null/UNKNOWN.

| B | Specificerat nytt bevis | Oberoende acceptansvillkor |
| --- | --- | --- |
| B01 | Source manifest med revision, exakt träd/filidentitet, genererade inputs och resolved include closure, checkout byte normalization | Match mot separat expected source; ingen egen attest |
| B02 | Exact release identity för driver/backend/specs/assembler/linker/helpers och verifierbar upstream origin | Oberoende verifierad distribution, full closure, inte driverhash endast |
| B03 | Resolved transitive headers, SDK/static/import libs/startup objects och faktiskt linker map | Alla faktiska inputs bundna till verifierat package; ingen inference från headernamn |
| B04 | Immutable runner/image, action refs, runtime/recipe och faktisk build input/output record | Exakt job/recipe/revision match; två separata byggmiljöer identifierbara |
| B05 | Independent builder output jämförs med exact candidate binary (digest/bytes) | Samma builder två gånger räcker inte; byte mismatch => HOLD, ingen retry för att få PASS |
| B06 | Exact legitimate distribution/publisher/channel, version/digest, trust/signature evidence | Separat verifierad publisher/chain enligt vald policy, inga osignerade ad hoc-owner downloads |
| B07 | Actually loaded module closure, dynamic loads, normal OS loading/AV-policy och runtime pin | Förhandskvalificering i separat miljö; faktisk owner-load observeras först efter nytt beslut |

Första granskningsleverans får återanvända exakta repo-pins men får inte hämta packages/SDKs, läsa creds/privata data eller skriva workflow. Om komplett candidate-spec inte kan definieras utan ny aktivitet, stoppa exakt där och presentera begränsad scope/identity/tids-/kostnadsplan för Robert. Ingen validerad B-rad idag: 5 PARTIAL, 2 MISSING, 0 full.

**4a.1g2 – endast efter separat ägarbeslut:** materialt nytt isolerat kvalificeringsprov för en exakt vald kandidat under normalt OS-skydd (förslag till scope fastställs först). Byggproveniens, distributionskontroll och oberoende build jämförelse hålls isär från runtime-observation. Kvalificera sedan de saknade Windows-native seams S01–S12, P01–P06, faktisk bounded cancellation/kill/reap och owned cleanup; egress witness måste visa enforcement, inte socket-error eller utebliven aktivitet. Ingen public artifact med privat data eller automatisk release. Ingen ny generell transport, inget återanvändande av historiskt token/receipt. Ingen omkörning eller budget godkänd här.

## 4. Granskarval: tre separata roller, ännu ingen utnämning

- **Utförare/build producer:** kan föreslå implementation och samla avgränsad evidens, får inte ensam kvalificera egen build.
- **Oberoende qualified reviewer/witness:** behöver faktisk kompetens och separat åtkomst till exakt source/build/distribution/Windows isolation-evidence, ska kunna bedöma B01–B07 och S01–S12 samt själv kontrollera förväntad pin och observerad process/cleanup; deklarera konflikter, skillnad mellan documentary advisory och faktisk observation. Inte bara modellnamn eller positiva svar. Inga privata uppgifter i publik review.
- **Robert:** beslutar om kandidat, reviewer, scope, tid och kostnad efter review; inte ersättning för technical witness.

Tidigare Mistral-utkast var begränsad dokumentrådgivning och inte teknisk attest. Ingen ny kontakt, modell, extern granskare eller budget godkänd; ChatGPT:s egen implementation är inte oberoende. 4a.1g1 kan förbereda nomineringskrav, men kan inte tillsätta eller verifiera reviewer utan underlag/ägarmandat.

## 5. Uppdaterad ordning och stoppvillkor

4a.1f merged → 4a.1g route decision (denna doc) → **4a.1g1 exact package specification + reviewer eligibility/scope proposal** → 4a.1g2 separat disposable qualification (endast separat godkänt) → 4a.2 separat owner-local synthetic once efter full preflight → 4a.3 actual HTTPS systemtrust/identity/egress and private custody → 2b.5/2c/3 separate source metadata/original/archive grant. GD9.6e5c/d/f, GD9.7 och 032 HOLD. Historiskt artifact-expiry 2027-01-04 19:28:35 svensk tid, faktisk tillgänglighet unknown; ingen forcering, retention-ändring eller retry.

Owner candidate/reviewer/exact phase plan/grant/kill-reap-cleanup budget/hard physical wire cap fortsatt null. Sex preflight UNKNOWN, åtta gate-observationer NOT_RUN. Oförändrade logical limits: 4096 B per HTTP/pipe header separat, 256 KiB logical body per response, 4 responses/1 MiB aggregate, sentinel separat, 60s parent candidate deadline, 4 KiB proposed sanitized receipt. Ingen runtime/session/cost/real access authority. Ingen ny install, source/data status, workflow, policy, storage, Azure, Google Drive, OneDrive, Library eller produktion.

## 6. Referensidentiteter och dokumentkontroll

- `tests/test_sentinel_reference_laser_ftps_documentary_gate.py` — `3f3e8cb881cb3baea140d98400574d4951771ea6`
- `scripts/sentinel_reference_laser_windows_guarded_reader_job_composition.c` — `ee151718cf488161fd6b1350a4a3c1ab7ae43e4d`
- `scripts/.gitattributes` — `cb08b851f0cd73181052616becfaa0d50e3dc4f4`
- `scripts/sentinel_reference_laser_windows_evidence_contract.py` — `1770a0aa2118381d9aa77e8c2bef2ad0773eab5b`
- `scripts/test_inventory_owner_status_fixture.ps1` — `6268871a3fd49ff6b9bb2aa2918ef2fab6b41423`
- `scripts/sentinel_reference_laser_windows_pe_dependency_contract.py` — `66327f923fa7936f12177f33c07b92fd90703a18`
- `scripts/sentinel_reference_laser_windows_build_origin_contract.py` — `109b82a54ee12332640df39007652532084791cf`
- `scripts/sentinel_reference_laser_linux_namespace_fixture.py` — `f06c135f47ef43b562fa0eab66d15a08278b1318`
- `scripts/sentinel_reference_laser_windows_appcontainer_fixture.c` — `48f415e34ed5fe94ca2f6bfca3a57cf2e20a5c3a`
- `scripts/diary_aiv_https_custody_rehearsal.py` — `d5799b633dbee337b4ed4e93c35e43bd26f35ef9`
- `scripts/source_acquisition_https_rehearsal.py` — `3f2c71d5c9edec41da399e6e12b15c984c55fb9f`
- `scripts/source_acquisition_metadata_mappers.py` — `dab61272de988bb23a5b5102a88655f2b9ccc00b`
- `scripts/source_acquisition_policy_rehearsal.py` — `1d72652215f4d8b14282522f58e25912b6bcfa63`
- `tests/test_source_acquisition_https_rehearsal.py` — `bd4572e40ce11cea112f28be2c3503894f7b0fcb`
- `scripts/sentinel_reference_laser_https_transport.py` — `713e53e36c4e1c53bb3a786526bc79d23d02e35d`
- `scripts/diary_aiv_metadata_transport_rehearsal.py` — `d4b1f4269f3bdbfd175ab55142f70fb6ceee1d0e`
- `docs/SKOGSSIKT_GD9_6E6F2B4_NATIVE_METHOD_QUALIFICATION_20261228.md` — `42b3008424027bcb1ce3a25e75b4f4007d529cac`
- `scripts/sentinel_reference_laser_windows_file_contract.c` — `62ae3eed37a75c71d44fcc4e549e5e3ed11253ed`
- `scripts/sentinel_reference_laser_windows_reader_fixture.c` — `a61647e1e3b667f217847a519e765a0570b3b401`
- `scripts/sentinel_reference_laser_windows_job_fixture.c` — `994504e9d53f0e12e7a4f2f50a0be2cfe1a29607`
- `scripts/sentinel_reference_laser_windows_reader_job_composition.c` — `a1d9c42332ded0d236f215138423758e914c3281`
- `scripts/sentinel_reference_laser_windows_path_fixture.c` — `2eb80887c4aef47fdf736b2362afce8cab1ac96e`
- `scripts/source_acquisition_transport_rehearsal.py` — `37fe1cab0df3b8122dca681f5804db277b46865c`
- `docs/SKOGSSIKT_SHARED_FIELD_PRIVACY_P0_20261228.md` — `ced238acf22050af207a9fff82fa832f114247b4`
- `.github/workflows/sentinel-reference-eligibility.yml` — `8c17a4312b5fd0889d0f230f492680fb55f78e49`
- `scripts/ci_sentinel_windows_route.py` — `111467d8419ff6111afabb4e41e37acc56a0a895`
- `tests/test_ci_sentinel_windows_route.py` — `11603c987c794c78946a432a379732548e3a3567`
- `scripts/ci_sentinel_windows_benchmark.py` — `7648d8afae299031ef835044ad8788535937dad2`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1D_BUILD_EVIDENCE_MATRIX_V1.json` — `630a6c224b1a87c102aff0d41710e67543b10215`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1E_SHARED_WINDOWS_SUPERVISOR_20261228.md` — `efb0425faaed2fb893185d54af57c9876a18efa2`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1E_SHARED_WINDOWS_SUPERVISOR_V1.json` — `18a98650f07f3e0ffc69ca53b4a1a5c27792d909`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1_OWNER_LOCAL_PROVENANCE_V1.json` — `5bdd2a06397e312d7f14aeb3acb6e0466c416aff`
- `docs/SKOGSSIKT_GD9_6E6F2B4A_OWNER_LOCAL_ACCEPTANCE_20261228.md` — `8d97a61f2399baa4ae13ce5d2a10e11a16fb7943`
- `docs/WINDOWS_OWNER_EXECUTION_READINESS.md` — `6827f35cebdec4c9a3c47fd5be3690e5972bb67b`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1F_INDEPENDENT_ACCEPTANCE_PLAN_20261229.md` — `1d5f948cb2e6ae741c0663062585b95f2830e981`
- `docs/SKOGSSIKT_GD9_6E6F2B4A1F_INDEPENDENT_ACCEPTANCE_PLAN_V1.json` — `b64b0145d08817164523949ae86a61be09786f8d`

Exakta Git-blobbar verifierade genom GitHub readback (34 inherited + 2 merged plan pins). Statisk route-/artifact-kontrast läst direkt, ingen faktisk logg/artifact eller build hämtad. Publiceringspreflight: 23 observerade öppna PR sets med direct state/head/updated och filnamn, nio äldre endast överlappande central handover REVIEW, inga aktuella observerade målöverlapp; unikt tillägg på färsk main bevarar tidigare text, census ej atomärt lås. Incoming: tidigare UTKAST/README, inga observerade öppna AI-REVIEW title-issues. Ingen auto-merge.

Sex av sex ad hoc dokumentkontroller PASS: pin-identitet/uniqueness, fem PARTIAL, två MISSING, sex UNKNOWN, två specifika upload paths, inherited HOLD/no execution. Ingen runtime-test återkörd eller full schema/proveniensvalidering.

### Publication HOLD

Färsk omkontroll: #2637 öppnad, verifierad active overlap i docs/AI_HANDOVER.md. Publicering pausad enligt preflight, separat kandidatbranch endast denna doc, ingen central ändring eller PR. Efter terminal #2637: hämta aktuell main, kontrollera alla pins och öppna PR sets igen, bevara hela handover och lägg till unik sektion. Ingen auto-merge.

### Ny publiceringskontroll efter #2637 och #2638

#2637 verifierad mergad. Main `2a3ae39e5da966d522131a80cae3e161c1b512c1`: compare mot föregående bas visar separat diariedokumentation, privacy P0.4b kod/test/doc och tillägg i central handover. 36/36 tidigare pins återlästa exakt, 6/6 dokumentkontroller återkörda PASS. 23 observerade öppna PR sets direkt verifierade, nio äldre endast överlappande central handover REVIEW, inga aktuella observerade målöverlapp; äldre överlapp bedöms avgränsade genom en unik append, ej automatisk merge eller atomär reservation. Incoming tidigare UTKAST/README, inga observerade öppna AI-REVIEW title-issues. Full prior main retained. Inga nya runtime/build/provider/private data-åtgärder.
