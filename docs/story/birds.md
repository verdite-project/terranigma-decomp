# The birds: Sanctuar, Kingnest, Windvale, the gulls

Modules `sanctuar`, `kingnest`, `windvale`, `stopover`, bank D8.

| Map | Place | Who |
|---|---|---|
| `$04E` | in front of Sanctuar | a sad bird that heals the hero (`$235` `FLAG_SAD_BIRD_MET`) |
| `$04C` | Sanctuar | birds, an owl and its friend, a singer who changes the tempo of the song |
| `$04D` | Kingnest | Kingbirds, chicks, a merchant, three gulls, the King at the top |
| `$050`, `$051` | Windvale | a gull; the stone of the spirit of the wind |
| `$415`-`$419` | stopovers | one gull each |

## Events

1. The King tells of the missing wind (`$041` `FLAG_SENT_TO_WINDVALE`). Now each gull in Kingnest offers the flight.
2. `$051`: the third hit on the stone wakes the spirit (`$040` `FLAG_WIND_BACK`). Game variable 0 counts the hits of the visit, `$80` those of all visits.
3. The gull flies back at once (`$0AF` `FLAG_GULL_FELT_WIND`).
4. The King gives the WindPin (item `$0C`, `$043` `FLAG_WIND_PIN_GIVEN`). Without room for it: `$245` `FLAG_WIND_PIN_WAITS`.
5. Then the three gulls have different goals: Windvale, the island Kamiyo (`$415`), Safarium (`$053`).

The King is away from the first growth of Freedom (`$404`) until the hero has bought him free on the black market (`$258` `FLAG_KING_BIRD_FREED`, `freedom_people`).

## Flights

All use `COP_ENTER_WORLD_MAP5` with the number of the place.

| Number | Goal | From |
|---|---|---|
| 0 | Windvale | Kingnest |
| 1 | Sanctuar | Windvale, Safarium, `$415` |
| 2 | Safarium | Kingnest |
| 3 | Kamiyo, `$415` | Kingnest |
| 5 | Australia, `$417` | Alaska |
| 6 | South America, `$416` | Greenland |
| 7 | Alaska, `$419` | Australia |
| 8 | Greenland, `$418` | South America |

After `$161` the gulls answer with dots only, and still fly.
