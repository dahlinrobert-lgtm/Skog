# PM-033 – historisk designpost (arkiverad 2026-12-19)

Ägarbeslut: en aktiv PM-033, samma issue #888. Ursprunglig designpost nedan är ordagrant bevarad; den beskriver dåvarande läge, inte aktuell status.

### PM-033 – Nationell insamlingsmotor för Skogsstyrelsens avverkningsdata

| Fält | Värde |
|---|---|
| Prioritet | P1 – källfullständighet och tillförlitlig historik |
| Status | In progress – designfas; ingen nationell import aktiverad |
| Mål | Bygga verifierbar nationell insamling för planerade avverkningsanmälningar, utförda avverkningar och Samråd point/line/area |
| Issue | [#888 – PM-033](https://github.com/dahlinrobert-lgtm/Skog/issues/888) |
| Utgångsläge | Samråd och utförda avverkningar är Gräsmyr 10 km. Planned-harvest är en bounded probe om 3 × 100 poster och inte en komplett scan. Nationella brandområdesarkivet är en verifierad teknisk referens för ID-inventering, batchar, avstämning och PR-publicering. |
| Faser | 0: read-only källkontrakt/design. 1: fullständig planned-harvest scanner. 2: nationellt completed-harvest. 3: nationellt Samråd. 4: två kompletta jämförbara körningar, kapacitetsmätning och separat schemaläggningsbeslut. |
| Acceptanskriterier | Full nationell täckning verifierad per lager/partition; manifest med scope/schema-hash, status, antal och SHA-256; säkra återupptagbara checkpoints; ofullständiga körningar lämnar senaste kompletta snapshot orörd; tester för dubbletter, saknade/oväntade ID:n, transfer limits, avbrott och scopeändring. |
| Stoppregler | Frånvaro är aldrig bevis på borttagning, avbokning eller utförd avverkning. 300-radersproben kallas aldrig komplett. Ingen kundvisning eller kundavisering. Rättigheter bedöms separat per lager och ändamål. |
| Nästa steg | Read-only inventera planned-harvest ArcGIS metadata och querybeteende innan implementation av fullständig scanner. |

