# Games, food, inns, lottery, the makers

Bank D5, apart from the towns they stand in.

## Games, module `minigame`

| Game | Map | Won when | Flag | Prize taken |
|---|---|---|---|---|
| beasts out of holes | `$057` | 30 hits in the time | `$248` `FLAG_BEASTS_WON` | `$95D` |
| speed eating | `$0BD` Loire | 25 points | `$249` `FLAG_CAKES_WON` | `$95E` |
| foot race of the animals | `$049` | goal in less than 1500 frames | `$24A` `FLAG_FOOT_RACE_WON` | `$95F` |
| Cream-a-Cat | `$3BC` Liotto | twelve cats with eight throws | `$24B` `FLAG_CATS_WON` | `$95C` |
| noodles | `$3E1` Neotokio | as many bowls as the rival in 1800 frames | `$24C` `FLAG_NOODLE_KING`, can be lost again | `$95B` |
| chicken race | `$32F` | bets of 50 gems, odds drawn for each race | - | - |

A guard nobody sees stands before each prize until the flag is set; the chest itself sets the last flag. Prizes that are won and still lie there stop most hosts from another round.

The race is not fair play of chance alone: the script helps the chicken that was drawn as winner. The tip for 10 gems is right in one draw of four, else it is a chicken at random.

## Food, module `foodstand`

Every dish fills the whole life. Sellers take 5 to 15 gems; some dishes stand free on tables and stay eaten as long as their tile stands. Suncoast has a buffet (flag `$001` = paid), Nirlake a burger shop where a smile costs nothing. `$262` `FLAG_COUSIN_TALK`: the drink seller of Freedom has told of his cousin.

## Inns, module `inn`

The keeper takes the money and sets `$24D` `FLAG_ROOM_PAID`. That closes the way out and opens the bed. Who walks out all the same is asked, and loses the money. The bed clears the flag, `Sleep_NightScript` plays the night. `$24E` `FLAG_OLD_KEEPER_MET` is for the rude keeper in Freedom, who is replaced later. An unused keeper of Liotto lies in front of the others.

## Lottery, file `lottery` of the module `freedom`

A ticket for 20 gems, one of 64 numbers wins. Each state of the town has another first prize: `$24F`, `$260`, `$261` (`FLAG_LOTTERY1_WON`-`3`).

## Others

- `ghostgirl`: map `$3C7`, a girl held by a ghost; `$2B0` `FLAG_GHOST_GIRL_FREED`, then Neotokio.
- `quintet`: the offices of the makers in Neotokio, open until `$0B9`. The programmer gets his free weekend (`$263` `FLAG_WEEKEND_ANNOUNCED`).
- `leftover`: scripts of the programmers and remains of the German game at the ends of the banks: two choosers of scenes, a text viewer.
