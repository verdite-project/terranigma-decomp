# People of the grown towns, home, sleep, advice

Bank D6. The towns themselves are the modules of the banks C8-CC (`loire`, `litz`, `freedom`, `nirlake`, `suncoast`); here stand those who come with their growth.

| Module and file | Who |
|---|---|
| `loire`, `homes` | houses of Loire, two who dream of shops |
| `litz`, `late_townspeople` | craftsmen, sardine factory, hospital, school |
| `nirlake`, `late_townspeople` | after the fire, firemen, city hall, streets |
| `freedom`, `late_townspeople`, `bird_seller` | streets, pub, fashion, television, black market |
| `suncoast`, `late_townspeople`, `honeymoon` | streets, telephone, a couple on their honeymoon |
| `town_growth` | the economist, one in each town, who tells what is missing for the next growth |

## Events

- Black market of Freedom: the big bird costs 5000 gems and is let go (`$258` `FLAG_KING_BIRD_FREED`), see [birds.md](birds.md).
- Suncoast `$404`: the husband has a fever. The Fever Medicine (item `$5B`) heals him, thanks are the WaterPin (`$238` `FLAG_FEVER_HEALED`).

## A home in Loire, module `loire`, files `apartment`, `boards`, `furniture_shop`, `realtor`

1. The realtor sells the room 101 for 800 gems (`$087` `FLAG_HOME_BOUGHT`) and gives the key; used on the door `$33D` it opens (`$0DA` `FLAG_HOME_OPEN`).
2. The clerk of the furniture shop follows a customer with a home. Pieces for 100 gems each: bed `$2A9`, dresser `$2AA`, desk `$2AB`, shelf `$2AC`, rug `$2C9`.
3. The own bed on `$33F` is an inn for nothing.

Boards and signs in the streets change after the death of the king (`$072`).

## Sleep and advice

- `sleep`: `Sleep_NightScript` is the night of all beds. Elle behind the curtain asks Ark not to come in (`$247` `FLAG_ELLE_REFUSED`). Fires and a bell.
- `advice`: fortune tellers in four towns, whose words follow the story; an expert for weapons on six maps; a reader in the tourist offices; the oil can on `$1E9` (`$264` `FLAG_OIL_CAN_SEEN`).
