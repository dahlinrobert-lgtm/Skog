# Skog/Skogskoll – projektbeslut

Detta register innehåller uttryckliga projektledningsbeslut. Tekniska beslut och källspecifika beslut ligger kvar i sina auktoritativa dokument och länkas här vid behov.

| Datum | Beslut | Konsekvens |
|---|---|---|
| 2026-11-18 | AI-projektledaren omfattar hela Skog/Skogskoll, inklusive data, GIS, infrastruktur, rättigheter, kundprodukt och kommersialisering. | Backlogg och roadmap får inte begränsas till kodutveckling. |
| 2026-11-18 | Agentens mandat är att föreslå och planera; användaren godkänner åtgärder. | Ingen automatisk merge, produktionsändring, datainsamling, rättighetsändring eller extern kommunikation. |
| 2026-11-18 | GitHub `main` och aktuell evidens är auktoritativa. | Äldre chattanteckningar och lokala kopior är inte statusbevis. |
| 2026-11-18 | Projektledarens första implementation ska vara read-only och byggas stegvis. | AI-automatisering får inte få skrivmandat till produktionsresurser. |
| 2026-11-18 | Ingen källstatus eller uppgiftsstatus får höjas enbart på grund av teknisk åtkomst, lyckad enstaka körning eller merge. | Kräver verifierad evidens och acceptanskriterier. |
| 2026-12-17 | Skogssikt ska ha en responsiv webbversion före eventuell separat mobilapp, med `https://skogssikt.se` som avsedd publik kundadress. | [Beslutad lanseringskanal i releaseplanen](PRODUCT_RELEASE_ROADMAP.md#12-beslutad-lanseringskanal--webb-före-separat-app-2026-12-17). Ingen publicering eller DNS-ändring godkänd här. |
| 2026-12-18 | NVR:s individuella viltolyckor får ett separat framtida releasespår; modul och versionsnummer avvaktas. | [Releaseplan](PRODUCT_RELEASE_ROADMAP.md). Äldre wildlife/1.1 är inte bindande kundplacering. NVDB aggregerad frekvens separat; ingen rättighets-, insamlings- eller publiceringsändring. |

| 2026-11-18 | Agent v1 ska börja med read-only GitHub-inventering och manuell workflow; ingen schedule eller språkmodell/API aktiveras i första steget. | Begränsar behörighet och kostnad tills rapportkvalitet och modellval har beslutats. |

## Beslut som väntar på användaren

Inga ytterligare produktions- eller arkitekturbeslut tas i denna baslinje. Förslag till framtida automatisering, modell/API-val, kostnadsram och körfrekvens ska presenteras separat innan implementation.


| 2026-11-19 | AI-projektledare v2b: användaren valde separat skyddad Git-historikbranch och indefinite retention (bevara tills vidare utan automatisk gallring). Beslutet gäller målbild; persistens är spärrad tills syntetiska tester, branchskydd, separata skrivbehörigheter, checksumma/readback/restore är verifierade och användaren godkänt aktivering separat. | [v2b-beslutsunderlag](PROJECT_MANAGER_AGENT_V2B_STORAGE_DECISION.md) |

## 2026-12-18 – AI-kollegor

Robert har valt ChatGPT som huvud-AI och önskar en stegvis ansvarstrappa för andra AI-kollegor (t.ex. Claude/Mistral), med möjlighet till motsvarande tekniskt ansvar på sikt men utan aktuellt byte av huvudrollen. [Ansvarspolicy](PROJECT_MANAGER_AI_RESPONSIBILITY.md). Modeller förblir inaktiva; inga leverantörs-, API-, kostnads-, data- eller behörighetsbeslut ingår.

Robert förtydligar 2026-12-18 att ChatGPT ska ha fortsatt huvud-AI/projektledarroll, medan uppgifter med stor token-/kreditåtgång eller avgränsad tung analys på sikt kan fördelas till kvalificerade AI-kollegor. [Resursmedveten arbetsfördelning](PROJECT_MANAGER_AI_EVALUATION.md). Inget byte av huvudroll, leverantörs-/kostnadsbeslut, extern datadelning eller aktiv delegation.

## 2026-12-18 – AI-kollegor, konsultkontinuitet

Robert vill kunna använda Claude, Gemini, Mistral eller annan AI för enskilda uppgifter och som manuell reserv när ChatGPT är otillgängligt på grund av användnings-/kreditgräns. ChatGPT fortsatt huvud-AI. [Startguide och beställnings-/leveransmall](PROJECT_MANAGER_AI_CONTINUITY.md) är föreslaget första steg; ingen faktisk leverantör, kostnad, överföring, API-aktivering, repo-behörighet eller ändring av huvudrollen godkänd här. Automatisk modellkontakt bedöms separat.
