# D2.5b1b — manual Mistral review preparation (2026-12-29)

## Owner decision and limits
Owner explicitly approved preparation of a separate manual Mistral review of the synthetic D2.5b1 packet. Owner B remains current: offline development without new authority contact. Preparation only; no automatic transfer, API, account access, dispatch, retry, fallback reviewer, new expense, real diary data or external source retrieval authorized or performed by this work. The owner controls any actual manual submission. No established independent adjudicator, gold, scoring or production authority.

#2635 verified merged at `3f6d1645486699c44c8c817552d1d108ab0ebbc2`; current main read and pinned at `9354de8a32bdd7ea8d994c165e57755d906e1977`. D2.5b1a handoff, packet, rubric, validators and existing acceptance rules unchanged.

## Owner-only preflight
Use a new separate Mistral session outside any shared project or development context; no connected repo, memory/project context, browsing, retrieval, plugins, or access to labels/predictions. If this separation is unavailable, stop or retain output separately as non-independent advisory only. Identify the actual model/version as displayed and date separately in the owner record (not extra JSON schema keys); use a single complete review and only an already-approved cost-free route, otherwise HOLD pending separate decision. No guarantee of service privacy, independence or provider-side file-byte custody. Do not send this owner plan, repository URLs, classifier, previous chats, other fixtures, provisional labels, counts by class or results to Mistral.

Download original files from the pinned revision for owner use only:
- [Packet](https://github.com/dahlinrobert-lgtm/Skog/blob/9354de8a32bdd7ea8d994c165e57755d906e1977/tests/fixtures/diary_nature_title_d25_review_packet.json)
- [Rubric](https://github.com/dahlinrobert-lgtm/Skog/blob/9354de8a32bdd7ea8d994c165e57755d906e1977/docs/LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md)

| Input | Bytes | SHA-256 |
|---|---:|---|
| diary_nature_title_d25_review_packet.json | 10589 | f29c9adf407f8529b8642a67e0ef163e2de83584cc13d3886c51487db6f795bd |
| LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md | 3129 | f998d5aac9afc14d73f615b35faefa803c2c14dd96d4a5e22eab0c8c7816eae6 |

Preserve original bytes; attach exactly these two files, not links. Owner can use existing create-only handoff module or check the downloaded originals locally (e.g. PowerShell Get-FileHash -Algorithm SHA256). The following neutral instruction conveys only scope, the two names and provided hashes. It does not disclose answers.

## Prompt (only this block plus exact two files to the reviewer)
```text
Du är granskare av syntetiska ärenderubriker. Använd endast de två bifogade originalfilerna:
- diary_nature_title_d25_review_packet.json
- LANSSTYRELSEN_DIARY_D2_5_REVIEWER_RUBRIC.md

Paketets angivna SHA-256:
f29c9adf407f8529b8642a67e0ef163e2de83584cc13d3886c51487db6f795bd
Instruktionens angivna SHA-256:
f998d5aac9afc14d73f615b35faefa803c2c14dd96d4a5e22eab0c8c7816eae6

Följ instruktionen exakt. Returnera ett enda komplett JSON-objekt med alla 96 rader i originalordning, enligt angivet schema. Använd alias och roll, inte personuppgifter. Använd inga andra underlag, tidigare kontext, sökningar eller externa verktyg. Intyga endast villkor som faktiskt är uppfyllda. Om något saknas, om du tidigare sett utvecklingsetiketter eller modellresultat, eller om du inte kan lämna ett komplett svar, redovisa hindret i stället för att hitta på en godkänd kvittens.
```

## Receipt gate (not executed)
Preserve the complete returned JSON unchanged and exact owner-side metadata: actual displayed model/version or unknown, review date, separation and access settings, any prior exposure, and any truncation/limitations. Do not publish actual raw reply or private details in Git or public AI inbox. No automatic retry or stitching of partial results. A separate model or self-attestation cannot prove independence. If complete, validate exact pins, all 96 ordered unique IDs, reviewer role/alias, schema, bounds/consistency and attestations using existing D2.5b0 intake offline; evaluate custody and reviewer independence separately. An AI response is advisory until qualified for the intended independent evidence lane. Reconcile only after intake, distinct adjudication of disagreements and explicit freeze; D2.5b2 scoring remains HOLD. No real data/source/customer map admission.

## Local verification
Seven pinned file blobs (two reviewer files, three modules, two test files) matched Git object hashes in a disposable directory; an initial incomplete dependency checkout failed import, corrected by materializing the pinned preregistration module. Focused handoff/intake tests 18/18 PASS; actual create-only handoff 2/2 byte and SHA-256 parity, exactly two output files, 13,718 total bytes. No provisional label fixture or classifier materialized. Tool receipt: 96 cases, review_received=false, inference_count=0, decision=HOLD, dispatch_allowed=false, independence_verified=false, gold_frozen=false, scoring_allowed=false, production_allowed=false. No full-suite or actual Mistral execution claimed. No code, workflow, source status, data schema or production changes. Three central docs read; additive handover only. 
