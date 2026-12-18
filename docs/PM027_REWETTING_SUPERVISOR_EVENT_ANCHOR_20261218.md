# PM-027 – Separat syntetisk förankring av supervisor event-head

2026-12-18 (svensk tid). **NO-GO** för verklig sourcekontakt, produktionsauktoritet eller Azure-provisionering.

## Nuläge och testresultat

Skog [#1681](https://github.com/dahlinrobert-lgtm/Skog/pull/1681) mergad `31c6801e28864489fbce1d3575f72e6bf8544fd7`; [offline CI #27](https://github.com/dahlinrobert-lgtm/Skog/actions/runs/50182539343) rålogg 349/349 OK; snapshot #1668/customer UI #2328 success. Separat retained in-memory event-head witness staged med fjärde distinct test-HMAC key, fixed policy/custody epoch och event seq/digest/prev/kind, bounded single-use fixture challenges och exakt current-proof vid open/reserve. Local intent commit + witness CAS/ACK/exact readback före worker dispatch; local outcome + witness exact successor före receipt. Mismatch/outage/lost intent ACK => no dispatch/hold, lost confirmation advance => reopen mismatch; lost confirmation ACK efter båda commits ger ingen automatisk retry och fresh exact reopen/dedup. Unknown outcome förblir hold. Ingen auto-repair eller enrollment från lokala filer. 359/359 lokala Python 3.12 tester OK (+10), hosted CI återstår.

## Kontrakt

- Fjärde testnyckel om 32 byte; exakt canonical HMAC proof binder repository, fixture schema, operation, challenge, issued/expires, custody/policy epoch/digest, seq/prev/current event digest och eventtyp. Max 1024 challenges, varje challenge engångs i retained fixture; max 10 sekunders syntetiskt intervall, exklusiv expiry. Lokal verifierare jämför full proof och retained head, inte bara MAC. Witness explicit genesis och CAS mot eget retained head, aldrig adoption från lokala data.
- Befintliga tre SQLite-filer och standalone negative control bevaras; privata fixture hooks under local history validation och efter commits. Intent får dispatcha först efter exakt witness successor ACK och local/witness readback. Confirmation/hold publicerar fixture receipt först efter motsvarande successor. Sticky gate failure, ingen automatisk återförankring av missad event. Pending eller unknown/terminal hold förblir spärr.
- Vid förlorad confirmation ACK efter båda exakta commits hålls aktuell instans. Ny explicit reopen med fresh proof kan konstatera redan konsumerad approval, inte replay eller automatisk retry; vid saknad advance nekas reopen.
- 10 nya offline tester: exact intent före dispatch och confirmation/dedup, witness outage, lost intent ACK/third rollback, lost confirmation advance, lost confirmation ACK, worker crash/unknown_hold, stale valid MAC, expiry/replay/tamper/wrong key, all-local rollback med/utan retained witness och duplicate challenge. Alla tidigare 349 tester ingår i full suite. Live workflow och transport orörda.

## Begränsningar

Retained witness blockerar third-only rollback före journalmutation och all-three rollback; negativ kontroll: om även witness försvinner/återskapas kan fixture replay ske. Test-HMAC och tidsintervall är syntetiska, witness memory-only i samma process, inte oberoende custody, verklig tid/MFA, sourcekontakt eller recovery. Ingen verklig parent-exit med retained separat process verifierad här.

Samtliga verkliga authority/clock/custody/ledger/execution/source/live/publication-flaggor förblir false. Befintlig Azure policy Unlocked/1 dag, Shared Key allowed och potentiellt breda role grants inte verified witness. Ingen autentisering eller nätverkskontakt.

## Nästa steg

Nästa: efter merge/grön CI, utred separat beständig witness-domän och explicit recovery/epoch transition med fail-closed, aldrig auto-unhold/restore/replay; verifiera retention och fresh head vid separat processförlust. Ingen faktisk Azure-provisionering, provider/roll/lock/kostnad eller liveapproval godkänd. Ägarval personlig autentisering + separat teknisk requester oförändrat, Control no-self-approval oförändrad. F03/MFA/effective RBAC/ABAC/Shared Key/SAS/skyddad admin-/restore-domän kvarstår. PM #103 12/56 adapterevidens, 44 utan; återvätning unknown, ingen ny inventory/källrapport. Source status/data overview bedömda, ej ändrade. Inga kund-/rättighets-/schema-/publiceringsändringar.
