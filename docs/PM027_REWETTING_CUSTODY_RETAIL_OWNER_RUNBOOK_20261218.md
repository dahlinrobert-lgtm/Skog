# PM-027 – Versionslåst offentlig prisobservation (2026-12-18)

**Status: plan only / separat ägargodkännande krävs.** Ingen pris-API-kontakt utförd. Ingen Azure-inloggning, prenumerationsändring, resurs, kostnadsbudget, källa eller pilot godkänd.

## 1. Verifierad förutsättning

[#1747 mergad](https://github.com/dahlinrobert-lgtm/Skog/pull/1747) `bb6a4c57d84d93df888e0c9df386d0eb704ee6db` (PR head `8bb8431c22da7cb76aa995ca8642a586f317c216`). Första försöken avbröts i checkout med GitHub-anslutningsfel, inte testfel. Samtliga tre omkörningar success: [offline CI #41](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763522), job 155449440654 rålogg **588/588 OK, 21.483 s**; [snapshot #1735](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763600) job 155449459417, 2942 tests, success; [UI #2461](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50377763533) job 155449454550, 122+3+14+26 = 165 godkända. Exakt script från merge-commit matchar läst main och PR-verifierad blob `516d25c92cce2e271def30fbfa83034129998a72`. SHA-256 beräknad på lokala exakta UTF-8 bytes: `15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764` (6666 byte). Offline `--plan` och `--help` kontrollerade.

## 2. Scope som får godkännas separat

En manuell logisk HTTPS GET, inga redirects/retries/pagination, endpoint `prices.azure.com/api/retail/prices`, endast USD Consumption, Sweden Central, Storage, General Block Blob v2, Hot ZRS. Produkt- och SKU-etiketterna är discovery candidates; inte verifierad regional SKU. Max 20 s och 256 KiB; direkt HTTPS med plattformens trust, inget proxy-anrop, ingen Azure CLI/auth/subscription/keys/SAS, ingen sourcekontakt. Ingen data från projektet skickas. Ägaren får välja befintlig privat POSIX shell (t.ex. Cloud Shell som redan används). GitHub-kodhämtningen är en separat publik, SHA-pinnad förberedande GET, inte ett pris-API-anrop.

Efter merge av denna dokumentation och uttryckligt separat ägargodkännande av ovanstående scope får ägaren köra blocket en gång. Lokal prompt är en extra manuell spärr, **inte** durable one-shot authority eller F03. Avbryt vid fel, ingen omkörning utan separat review. Bash file-size limit för curl under blocket (256 KiB eller striktare beroende på POSIX-läge), curl `--max-filesize`, exact byte count, HTTP 200 gate, hash före plan och före review. Ingen direkt exekvering av hämtad kod utan hash. Om nätet kräver proxy eller kommandon saknas: HOLD; ändra inte transporten på eget initiativ.

## 3. Runbook (ej körd mot verklig endpoint)

```bash
(
set -euo pipefail
umask 077
DIR="$(mktemp -d)"
FILE="$DIR/rewetting_pilot_custody_retail_review.py"
EXPECTED="15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764"
PINNED_URL='https://prices.azure.com/api/retail/prices?currencyCode=%27USD%27&%24filter=armRegionName+eq+%27swedencentral%27+and+serviceName+eq+%27Storage%27+and+productName+eq+%27General+Block+Blob+v2%27+and+skuName+eq+%27Hot+ZRS%27+and+priceType+eq+%27Consumption%27'
printf 'Private local evidence directory: %s\n' "$DIR"

# Preparatory GitHub code retrieval (not a price API call).
STATUS="$(ulimit -f 256 && curl --disable --proto '=https' --noproxy '*' \
  --silent --show-error --fail --connect-timeout 10 --max-time 20 \
  --max-filesize 262144 --retry 0 --output "$FILE" --write-out '%{http_code}' \
  --url 'https://raw.githubusercontent.com/dahlinrobert-lgtm/Skog/bb6a4c57d84d93df888e0c9df386d0eb704ee6db/scripts/rewetting_pilot_custody_retail_review.py')"
test "$STATUS" = 200
test "$(wc -c < "$FILE")" -eq 6666
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c
URL="$(python3 -I -B "$FILE" --plan)"
test "$URL" = "$PINNED_URL"
printf 'Planned (public, unauthenticated): %s\n' "$URL"

# Stop unless separately authorized by the owner after review.
read -r -p 'Separate owner approval for one public GET? Type PM027_PUBLIC_RETAIL_GET_ONCE: ' CONFIRM
test "$CONFIRM" = PM027_PUBLIC_RETAIL_GET_ONCE

AS_OF="$(date -u +%F)"
RAW="$DIR/retail.json"
STATUS="$(ulimit -f 256 && curl --disable --proto '=https' --noproxy '*' \
  --silent --show-error --fail --connect-timeout 10 --max-time 20 \
  --max-filesize 262144 --retry 0 --output "$RAW" --write-out '%{http_code}' \
  --url "$URL")"
test "$STATUS" = 200
test "$(wc -c < "$RAW")" -gt 0
test "$(wc -c < "$RAW")" -le 262144
printf '%s  %s\n' "$EXPECTED" "$FILE" | sha256sum -c
python3 -I -B "$FILE" --input "$RAW" --as-of "$AS_OF"
)
```

Skriptgranskaren är oförändrad från #1747. `bash -n` OK, 6 lokala syntetiska runbook-scenarier med mockad curl (ingen nätverkstrafik): approval denied, GitHub redirect, price redirect, mismatch script hash, invalid JSON, valid candidate report; samtliga gav förväntat stopp/resultat och 1 eller 2 mock calls. Ingen bekräftelse av live TLS/HTTP, faktiskt svar eller miljö. Retained raw i privat temporär katalog, dela endast normaliserad rapport eller fast felstatus; inga kontouppgifter. Om HTTP status ej 200, pagination, tomt svar eller oväntad label/date/tier: HOLD, inget prisurval, ingen automatisk uppföljning. Rapportens as-of är observationsdatum, inte betrodd oberoende klocka.

## 4. Fortsatt plan

- Efter ägarbeslut och rapport, jämför originalets deklarerade hash/bytes och public meter fields med scope. Candidate rows är inte en offert eller verifierad full kalkyl. Vid ofullständigt svar: separat smalare query, inget implicit tillstånd.
- Kartlägg varje faktisk meter och tier, enhet, datum, retention, volym och övriga tjänster innan samlad kostnad; tidigare 23.30–78.71 USD/mån är delscenarier, inte budget. Ingen kostnadsgodkänd infrastruktur.
- P01–P10 fortfarande OPEN; separat G5 disposable plan och ägarbeslut för eventuella resurser/roller/operationer/kostnad. G6 kräver faktisk retained authority, F03 identity/clock, CAS/immutable census/restore evidence. G7 separat aktivering.
- F03 publisher-wait/auth/clock oförändrat. PM #103 senaste verifierade här 12/56, 44 utan; återvätning unknown. Ingen källkontakt/kundfeed/rättighetsändring; G2/G3 design, G4 offline, G5–G7 NO-GO.


## 5. Uppföljning 2026-12-18 – owner observation HOLD

[#1751](https://github.com/dahlinrobert-lgtm/Skog/pull/1751) mergad `003b3a28effeee3d122328d51f27e3c3fb94023d`. Ägaren gav separat uttryckligt godkännande av **ett** offentligt HTTPS-prisanrop, ingen provisionering/källkontakt/budget. Ägarens återrapporterade Cloud Shell-transkript visar två separata temporära arbetskataloger, godkänd script-SHA och plan-URL i båda, överlappande terminalpromptar/kommandoinklistring och två slutrapporter med `status=hold_invalid_or_incomplete_response`, samtliga authority-flaggor false. Detta är owner-reported, inte oberoende transport- eller rådataverifiering. Två prisförsök indikeras starkt (scopeavvikelse); exakt antal externa requests är inte verifierat. Godkännandet betraktas förbrukat/ej återanvändbart; **inga ytterligare GET eller automatiska retries**. Den manuella prompten är inte en durable one-shot authority. Inget prisurval, ingen budget/provisionering/källa/kundändring.

Eftersom CLI medvetet returnerar endast generell HOLD-status är faktisk första rejection ännu okänd (kan t.ex. vara tom sida, pagination, filter, primary meter eller datum). Nästa steg: behåll aktiv ephemeral Cloud Shell, läs endast de två befintliga lokala response-filerna med regular-file/O_NOFOLLOW, max 256 KiB och exakt storlek, verifiera reviewerns 6666 byte och SHA-pinnen före exekvering av exakt verifierade bytes. Anropa oförändrad `inspect(raw, as_of="2026-12-18")` offline, fånga `Rejected` och skriv endast fast allowlistad reason, capture-index, byteantal och SHA-256; försvunnen/ogiltig fil => HOLD. Inga rådata, endpoints eller tokens skrivs; aldrig följ pagination. As-of är uttryckligt observationsdatum, inte betrodd oberoende tid. Diagnostik med två lokala syntetiska responses (tom och paginerad) verifierad: `empty_or_oversized_page` respektive `pagination_incomplete`, inga nätverksanrop. Owner-instruktion för befintliga filer skickad i chatten, väntar på rapport; råfil/hash/reason inte ännu verifierade. Om sessionen stängts och data saknas, dokumentera evidence unavailable; separat bedömning/godkännande innan eventuellt nytt försök. G5–G7 NO-GO, P01–P10 OPEN, F03 oförändrat.


## 6. Uppföljning 2026-12-18 – primary-meter HOLD

[#1759](https://github.com/dahlinrobert-lgtm/Skog/pull/1759) mergad `346fac7d83d9addbfd6cc085d4db79c4f62812b9`. Owner-reported offline diagnosis, capture 1: `primary_meter_not_verified`, bytes 5096, SHA-256 `5d3dc777bc90f250d7b41521f8b28f210031b8823b3e0d06a44333e1b5d5a5`, status HOLD, network_used=false, price_quote_verified=false. Capture 2 `local_file_unavailable_or_invalid`, ingen verifierad hash/bytes; orsaken kan vara saknad, ogiltig eller otillgänglig fil, ingen recovery genom ny GET. Inte oberoende läst raw/payload/transport; exact count av tidigare externa requests fortfarande okänt. Pinned reviewer `516d25c92cce2e271def30fbfa83034129998a72` oförändrad på main. Den kräver att varje row har exakt JSON boolean true i `isPrimaryMeterRegion`; första fel indikerar att minst en row inte uppfyller detta, inte att samtliga är false eller att resten av data passerar.

[Microsoft Learn Retail Prices API](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices), primary meter filtering: standardfrågan returnerar även nonprimary meters; dokumenterad query parameter `meterRegion='primary'` med API-version 2021-10-01 eller senare (dokumenterat exempel 2023-01-01-preview; nyare versioners filtervärden case-sensitive). Detta är endast en framtida query-kandidat, inte verifierad regional tillgänglighet, inget nytt request och inget val av API-version ännu. Behåll strikt true-krav och alla befintliga valideringar; aldrig filtrera bort felaktiga rader eller acceptera missing/null/string som true för att passera. Inget prisurval från HOLD.

Nästa offline-only: på kvarvarande original, open regular file O_NOFOLLOW/O_NONBLOCK, storlek exakt 5096, hash exakt ovan; JSON duplicate keys/nonfinite constants rejected; count exakt, 1–64 dict rows, NextPageLink null. Returnera endast capture hash/bytes, row_count, exact_scope_rows (six fields), count true/false/missing/null/other för primärmätarflagga, status primary_flag_census_only och false price_quote_verified/network_used; ingen rådata, priser eller meter-ID skrivs. Separat owner-instruktion för befintligt filnamn skickad i chatten. Lokalt syntetiskt test: mixed flags + off-scope row (true=1, false=2, missing=1, null=1, other=2, exact_scope_rows=6/7), hash mismatch HOLD, pagination HOLD, duplicate JSON HOLD, 4/4 OK. Verklig census inväntas; om fil saknas HOLD. Därefter design-review av explicit query version/primary filter och case sensitivity med oförändrad strikt validator, separat ägarbeslut före eventuellt nytt offentligt request. Tidigare approval förbrukat, inga nya GET/retries. P01–P10 OPEN; G2/G3 design, G4 offline, G5–G7 NO-GO. F03/source/customer/rights/budget oförändrat.


## 7. Uppföljning 2026-12-18 – korrigerad capture hash-längd

[#1764](https://github.com/dahlinrobert-lgtm/Skog/pull/1764) mergad `fa5471a1906645a580102c2f380914c03fa99932`. Ägarens senaste flag-census ger `hold_file_pin_or_shape` och network_used=false/price_quote_verified=false. Vid omgranskning av rapporten i §6 konstaterades att det återgivna hashvärdet har **62 hextecken** i stället för 64. Detta var ett transkript-/inputfel som assistenten inte upptäckte när diagnoskommandot förbereddes; exakt ursprung till de saknade tecknen okänt. SHA-256 hexdigest är alltid 64 tecken. Den exakta jämförelsen i kommandot kunde därför aldrig passera för en giltig SHA-256. Detta är inte bevis för att filen saknas, ändrats eller är ogiltig. Korrigerar tidigare omnämnande som registrerad SHA-256: §6:s värde är en ofullständig återgiven sträng, **inte giltig verifierad capture-pin**. Tidigare owner-reported primary_meter_not_verified kvarstår som första rejection, flaggcensus ej utförd, capture 2 status oförändrad.

Nästa: separat offline local reobservation i samma session, exact regular file size 5096, O_NOFOLLOW/O_NONBLOCK, read 5097 max, reject wrong size, redovisa endast status local_reobservation_only/bytes/full SHA-256/sha256_length/network_used=false/price_quote_verified=false. Testat lokalt på syntetiskt innehåll: rätt 5096 bytes och digest 64 hex, fel storlek, missing, symlink; 4/4 OK. Kort single-line owner command skickad i chat. Färsk hash är **en separat observation**, inte bevis för kontinuitet med tidigare ofullständig pin; senare jämför explicit syntax/bytes och dokumentera limitation innan ny offline flag-census mot den färska pinnen. Om filen ej längre finns eller storlek avviker: HOLD/evidence unavailable, ingen recovery genom nätverk. Ingen pris-API GET, tidigare approval förbrukat, no retry. Dokumenterad primary-filter query candidate ej vald, ingen ny provider/budget/price authority. P01–P10 OPEN, G5–G7 NO-GO, ingen provisioning/källa/kund/rättigheter/F03-ändring.


## 8. Uppföljning 2026-12-18 – same-buffer local census

[#1765](https://github.com/dahlinrobert-lgtm/Skog/pull/1765) mergad `b89a83c960ed3ff9649842a025e914fb70f049b6`. Owner rapporterar successful local_reobservation_only från både PowerShell och Bash, vardera response_bytes=5096 och sha256_length=64, network_used=false/price_quote_verified=false. Den i chatten återgivna digest-strängen har fortfarande 62 hextecken. Därför kan den inte användas som verifierad extern pin; ingen gissning eller rekonstruktion, inget påstående om kontinuitet, oberoende transport eller att två shells är oberoende bevis. Capture 2 tidigare unavailable/invalid kvarstår.

För att undvika ytterligare manuell överföring av pin: nästa **fresh diagnostic same-buffer census** i Bash, endast befintligt filnamn: O_NOFOLLOW/O_NONBLOCK, regular file exact 5096 bytes, read max 5097, hash och JSON-parse av exakt samma bytes. SHA-256 exponeras som fyra 16-hex-delar och explicit length; JSON duplicate keys/nonfinite constants rejected; count exakt, 1–64 dict rows, NextPageLink null. Count true/false/missing/null/other för primärmätare, exact_scope_rows (six fields), row_count; inga individuella priser/meter IDs/raw. Status fresh_primary_flag_census_only, prior_capture_continuity_verified=false, price_quote_verified=false, network_used=false. Detta är medvetet en ny lokal observation utan tidigare pin, inte försvagad prisvalidator eller bevis på tidigare capture. Vid fil-/shape-fel HOLD. Lokala syntetiska 5/5: mixed flags + hash parts same buffer, wrong size, pagination, duplicate JSON, missing. Owner-instruktion skickad, verklig census inväntas. Efter rapport separat primary-only query design review om relevant. Ingen ny pris-GET/retry; tidigare approval förbrukat. P01–P10 OPEN, G5–G7 NO-GO, inga pris/budget/provider/källa/kund/rättigheter/F03-ändringar.


## 9. Uppföljning 2026-12-18 – primary-only query candidate

[#1769](https://github.com/dahlinrobert-lgtm/Skog/pull/1769) mergad `2046c21b683897c0f638045fe9696a79a6654891`. Owner fresh same-buffer report: 5096 bytes, 9/9 exact scope rows, true=7, false=2, missing/null/other=0, NextPageLink absent as continuation (reported next_page_present=false), network_used=false, price_quote_verified=false, prior_capture_continuity_verified=false. Four 16-hex parts sammanfogade till 64-hex digest `5d3dc777bc90f250d7b41521f8b28f210031b8823b3b3e0d06a44333e1b5d5a5` (fresh observation, owner-reported; inte oberoende bytes/transport eller kontinuitet med första capture). Två nonprimary rows förklarar HOLD i den observerade filen; inget prisurval från de sju raderna och inga övriga gates påstås passera. Capture 2 tidigare unavailable/invalid kvarstår.

Ny separat offline kandidat `scripts/rewetting_pilot_custody_retail_primary_candidate.py` väljer designmässigt det dokumenterade exemplet `api-version=2023-01-01-preview&meterRegion='primary'` ([Microsoft Learn](https://learn.microsoft.com/en-us/rest/api/cost-management/retail-prices/azure-retail-prices)). Case-sensitive labels/scope/currency oförändrade. `--plan` skriver endast exakt URL. `--input` kräver explicit as-of och exakt baseline reviewer local file; baseline 6666 bytes/SHA-256 `15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764` verifieras före compile/exec av exakta bytes, återanvänder samtliga befintliga row/size/date/shape/number/pagination gates. Ingen filtrering av felrader; bool true krävs fortfarande för varje row. Distinkt report schema med expected_url för candidate, baseline_validator_url separat och request_url_verified/source_transport_verified/authority flags false. Ingen network client, auth, pagination, meter selection eller summering. Baseline script oförändrat. 11 nya unittest, 26/26 targeted lokalt inklusive 15 tidigare; hosted full suite återstår. Workflow path filters utökade utan nya triggers/permissions.

Nästa: merge och hosted CI verification, exakt script-pin, separat explicit request review med lokal atomisk one-use claim (samma fasta scope, inte ny tempkatalog per paste), bounded response retention/rollback limitations. One-use claim design/implementation ännu inte klar; en ny owner approval måste föregå eventuellt nytt enda GET. Inget tidigare approval kan återanvändas, ingen faktisk query mot preview-versionen testad, no retry/pagination. Provider/pris/budget/total kostnad/behörigheter inte verifierade, P01–P10 OPEN, G5–G7 NO-GO. F03/källa/kund/rättigheter oförändrat.


## 10. Uppföljning 2026-12-18 – local one-use claim rehearsal

[#1771](https://github.com/dahlinrobert-lgtm/Skog/pull/1771) mergad `756fe6b7b67572bd8089f07d630c4b72d411ed37`. [CI #42](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50394885169) job 155482168488 raw log 599/599 OK (24.059 s), snapshot #1753/UI #2518 success. Candidate från main och merge, 4032 byte SHA-256 `cda48015ffa335ab62369d4cd81c0022519cab7b09e181aabfb90877b4e7a885`, baseline 6666 byte SHA-256 `15eedb6bf78353bb1213e678ef9c15aeb3352d52b429e4a67df59d4d67817764`. Exact `--plan` lokalt verifierad. Ingen live price response.

Ny offline `scripts/rewetting_pilot_custody_retail_one_use_rehearsal.py` binder exact candidate/baseline pins, fast GET URL, max 1 logical request/20 s/256 KiB/no redirects/retry/pagination i kanonisk **fixture** plan SHA-256 `aebb9da3b6cd1905c29109ff5df81e2eb12f858faada3f2173a21f8ee0201979`. Fast slot `pm027-retail-primary-observation-01.claim` i preexisting privat POSIX fixture root (euid, exact mode 0700, directory-no-follow); pin reads bounded exact regular file; atomic O_CREAT|O_EXCL relative to open directory FD, mode 0600, full record write, fsync(file) then fsync(directory), explicit local IO unknown hold. Existing marker av vilken form som helst blockerar utan read/delete/reissue. Short write,fsync/crash after creation => sticky hold medan katalog/marker bevaras; ingen cleanup/reset. Synthetic fixture_handoff flag only efter lyckad fsync, ingen callback/live transport/approval; execution_allowed/public_get_authorized/network_used och alla authority flags false. Root path är fixture input för tester, **inte** ett produktionsvalbart root. Negativ kontroll med annan/återskapad katalog visar att lokal spärr inte är oberoende custody, rollback-skydd eller globalt one-shot. Parent path/owner/root/session retention ej verifierad, inte tillräckligt för sourcekontakt.

13 nya tester, 39/39 targeted lokala inklusive tidigare 26, 8 faktiska parallella POSIX-processer exakt en fixture_handoff; remaining seven slot already present, process exit after durable claim replay blocked, wrong pins, root symlink/mode, marker corruption/symlink, short write/file- och directory-fsync-failure hold, recreated root negative control. Hosted full CI återstår. Workflow path filters utökade utan nya triggers/permissions. Inga externa calls.

### Avslutningsplan för pris-/custody-genomförbarhet (inte pilotaktivering)

1. Efter merge/CI: pin exact fixture implementation; förbered en separat inert integrerad acquisition gate med **fast provisionerad lokal katalog/samma slot för hela enskilt owner-godkännande**, ej temp per paste, verify no recreation/unknown local state, claim före injected exchange, unknown permanent hold, bounded 20s/256KiB, no retry/redirect/pagination, exact raw bytes retained and offline candidate review. Verifiera med mock transport och två parallella callers, crash före/efter exchange, no callback efter hold. Detta är inte ny G6 authority.
2. Efter godkänd mock och explicit review, separat ägarbeslut om en ny avgränsad public GET och exakt runner scope. Om katalog/session ej kan behållas, HOLD; ingen auto-reentry. Ägaren kan i stället välja att stänga delspår som cost unknown utan request. Ingen implicit approval från tidigare request.
3. En godkänd response är kandidatdata, inte komplett offert. Mappa meter/tier/date/enheter, uppskattade volymer/retention och övriga tjänster till full kostnad eller dokumentera saknade priser. Avsluta prisdelspår med verifierad kalkyl **eller dokumenterad blockerare**, inte implicit kostnadsgodkännande. Separat beslut om isolerat G5 disposable proof, fortsatt P01–P10 OPEN, G6/F03 identity/clock/retained authority/restore och G7 aktivering NO-GO. PM-027:s övriga prioriterade adapter-/dashboard-/daglig rapport-arbete är fortfarande separat från detta säkerhets- och prisspår.


## 11. Uppföljning 2026-12-18 – integrated offline fixture gate och beslutspunkt

[#1774](https://github.com/dahlinrobert-lgtm/Skog/pull/1774) mergad `fb45be3505493f0daba7d457dea5dd2a312bf534`. [CI #43](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50397179348) job 155490083824 raw log 612/612 OK (21.117 s), snapshot #1758/UI #2526 success. Exact claim implementation 4749 byte SHA-256 `fa76b397b253486a844982679482a173a26cbeb32457477ee789191f7f2e6cd8`.

Ny **offline-only** `scripts/rewetting_pilot_custody_retail_integrated_fixture.py`: exact byte pins för claim/candidate/baseline före compile; claim plan hash och URL match. Preexisting private root med explicit fixture dev/inode pin/euid/mode0700/no-follow, samma öppna directory FD för fixed claim slot och fixed response file, orphan response hold, O_EXCL/full write/file+dir fsync. Ingen root create/reset/cleanup. Injicerad mock exchange körs först efter claim; fixed GET-plan, raw nonblocking pipe med max 256 KiB+4 statusbytes, monotonic deadline max20 s, no framing pickle, endast HTTP-fixture-status 200 accepterad, direct child kill + bounded reap vid unknown/deadline. Ingen callback om claim/identity/retention-spärr nekar, no retries/redirect/pagination. Exact body candidate lagras create-only, fsync och byte-exakt readback före oförändrad strict offline review; även avvisad 200-body retained. Rapport endast kandidat-räknare/hash/bytes/fixture status och false authority flags; ingen faktisk prisoffert. Ingen live transport eller CLI. Injicerad callback är endast mock i tests, fork är inte en nätverkssandbox/process-tree isolation, deadlines gäller mock exchange, ej generell local I/O eller betrodd extern klocka. Root identity pin är fixture, ej verifierad enrollment/independent custody/rollback-skydd. Ingen påstådd live one-shot authority.

16 nya tests, 55/55 targeted lokalt inklusive tidigare 39: 2 samtidiga callers exakt en fixture response, replay no callback, parent exit efter claim före exchange/efter retention, child exit, interruptible timeout, oversized/full-cap, redirect/nonprimary/pagination reject, orphan response, changed root identity, wrong pin/deadline, exact retained/readback success. Hosted full CI återstår. Workflow path filters only.

### Beslutspunkt mot avslutning

- Efter merge/green hosted CI är den integrerade **offline**-kedjan för detta prisdelspår testad. Inga ytterligare generella synthetic safety-loopar planeras om inte CI/review identifierar konkret brist.
- Ägaren kan avsluta prisdelspåret som **cost unknown / documented blocker** utan ny nätverkskontakt, och prioritera adaptermappning/daglig rapport/autentiserad dashboard.
- Om en sista public price observation önskas: granska först separat exakt live runner/runbook (inte denna mock), förankra fixed root/slot i bevarad ägarmiljö med root identity och HOLD om förlorad/session återställd; pin scripts/plan, en enda bounded GET direct TLS, no retries/redirects/pagination, ingen Azure auth. Separat uttryckligt owner decision innan request, tidigare approval förbrukat. Inte ny sourcekontakt eller provisionering. Vid fail/incomplete, stäng cost unknown utan automatisk omkörning; vid komplett response, review meter/tier/date/enheter, övriga services och total kostnad eller dokumentera resterande blockerare. Ingen pris/budget/independent custody/effective access/provider verifierad ännu.
- PM-027 i sin helhet är inte avslutad. P01–P10 OPEN, G5–G7 NO-GO, F03 publisher-wait/auth/clock, källa/kund/rättigheter oförändrade. Source status/data overview bedömda, ej ändrade.

## 12. Slutstatus 2026-12-18 – prisdelspår avslutat med cost unknown

[#1776](https://github.com/dahlinrobert-lgtm/Skog/pull/1776) mergad `741a79d7011b991c7ecb478b73803c2d2d41e871`; [offline CI #44](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398604995), job 155494898291 rålogg **628/628 OK (21.498 s)**, [snapshot #1762](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398605143) och [UI #2530](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50398604989) success (workflow conclusion).

Ägarbeslut 2026-12-18: avsluta det separata offentliga Azure-prisdelspåret som **cost unknown / documented blocker** och fortsätt källadaptrar, daglig rapport och dashboard. Ingen ytterligare GET, retry, live runner eller generell syntetisk pris-loop planeras. Tidigare engångsgodkännande förbrukat. Ingen verifierad prisoffert, total kostnad, budget, provider, effective access eller independent custody. Syntetisk lokal claim är inte varaktig/global one-shot authority. P01–P10 OPEN, G5–G7 NO-GO; F03 publisher-wait/auth/clock oförändrade. Separat beslut och nya konkreta bevis krävs om custody-spåret senare återupptas; inget disposable proof, provisioning, Azure-ändring eller sourcekontakt är godkänt.

Nästa konkreta PM-027-steg: (1) hämta senaste tillgängliga read-only inventory och PM-collector på main i projektledarrepot, kontrollera run/revision/artifact, katalogens aktuella produkt-/lageridentiteter och adaptertäckning; #103 (12/56, 44 utan) är tidigare verifierad referens, inte ett nytt livevärde. (2) välj en namngiven källrad utan adapterevidens med redan tillgänglig exakt metadata/manifest-evidens; stage separat PR med positiva, missing/ambiguous/stale och false-completeness-fall; ingen payload-readback eller extra källkontakt i collectorn. (3) efter merge verifiera nästa jämförbara inventory och full daglig rapport (freshness per cadence, alla källrader, explicita unknown/coverage gaps). (4) verifiera autentiserad dashboard i avsedd miljö separat; inga kundfeed-/avisering-/rättighetsändringar. PM-027 overall fortsatt OPEN, ingen ny numerisk täckning påstås här.
