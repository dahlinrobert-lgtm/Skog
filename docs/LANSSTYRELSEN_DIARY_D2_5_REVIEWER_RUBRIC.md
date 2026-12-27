# D2.5 — granskningsinstruktion (endast syntetiska ärenderubriker)

Till granskaren: använd endast den separata titel-only-filen `diary_nature_title_d25_review_packet.json` och denna instruktion. Läs inte utvecklarens preliminära etiketter, kod, tidigare modellresultat eller externa källor. Ingen kontakt med myndighet eller behandling av verkliga ärenden krävs. Klassificera rubriken, inte en påstådd genomförd åtgärd, ett beslut eller ett geografiskt läge.

- **CANDIDATE:** explicit eller konkret parafraserad föreslagen/beskriven naturvårds-, restaurerings- eller skyddsåtgärd med rimligt syfte, inte administrativ, negativ, blandad eller oklar. Ange enbart alla starka belagda teman: `burn` (naturvårdsbränning), `wetland` (hydrologisk våtmarksrestaurering), `watercourse` (vattendragsrestaurering/passage), `forest_care` (naturvårdsinriktad träd-/beståndsskötsel), `habitat_care` (specifik livsmiljö-/artvård), `area_protection` (formellt eller avsett områdesskydd/avtal). Stratum `explicit`, `paraphrase`, `multitag` (fler än ett tema).
- **REVIEW:** relevant men osäkert, tvetydigt, negativt/återkallat/uppskjutet, administrativt, blandat eller ofullständigt. Stratum `negative`, `administrative`, `mixed`, `ambiguous`. Vid flera försiktighetskategorier välj starkaste i ordningen negative > administrative > mixed > ambiguous. Inga starka teman i etiketten. Vid osäker negationsräckvidd avstå från kandidat.
- **NO_SIGNAL:** konventionell vattenverksamhet eller produktion, lexikal tillfällighet eller orelaterad verksamhet utan konkret naturvårdssignal. Stratum `conventional`, `lexical`, `unrelated`. Inga starka teman. NO_SIGNAL betyder inte att ett ärende har avbrutits eller saknas.

Returnera exakt 96 rader i paketets ID-ordning, inga bortval eller nya rubriker. Använd alias och roll, inte personnummer, e-post eller privata uppgifter. Rationale är en kort titelbaserad motivering (max 512 tecken); ange `uncertain: true` endast vid REVIEW och uttryck kvarstående osäkerhet. Ingen utomstående information, personuppgift, geografi eller åtgärdsauktoritet.

JSON-format (ett fiktivt exempel på rad, ersätt med samtliga 96 rader; hämtade SHA-256-värden anges av den som lämnar ut det exakta paketet):

```json
{
  "schema": 1,
  "packet_sha256": "<paketets SHA-256>",
  "rubric_sha256": "<instruktionens SHA-256>",
  "reviewer": {"alias": "<granskaralias>", "role": "<roll>"},
  "attestation": {
    "not_development_author": true,
    "titles_and_rubric_only": true,
    "no_provisional_labels": true,
    "no_classifier_or_predictions": true,
    "no_external_source_material": true
  },
  "rows": [
    {"id": "<ID>", "disposition": "REVIEW", "stratum": "ambiguous",
     "topics": [], "uncertain": true, "rationale": "Rubriken ensam är inte entydig."}
  ]
}
```

Intyga bara dessa villkor om de faktiskt är uppfyllda. Om du sett utvecklingsetiketter eller modellresultat, ange det till beställaren; den blinda granskningen ska då inte användas som oberoende bevis. Inga klassificeringsresultat eller klassfördelningar ges till granskaren i förväg.
