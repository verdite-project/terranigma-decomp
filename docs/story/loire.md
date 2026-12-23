# Loire

The castle: [loire_castle.md](loire_castle.md). The flat, the furniture and the people of the grown town: [people_of_the_towns.md](people_of_the_towns.md).

Module `loire`, banks C9 (`$D83A`-`$E881`), CA and `CB:F2A3`. The castle is another module.

| Maps | Time |
|---|---|
| `$0BE`-`$0D1` | village under the King, during the election, and under Louis (`$25C`) |
| `$0D3`-`$0EF` | town under Jean (`$078`) |
| `$0F0`-`$0FC`, `$320`-`$34A` | city (`$079`) |
| `$071`, `$073`, `$194`-`$1A2` | toll gate, Molly's hut, Norfest |
| `$204` | dream of Storkolm |
| `$44A`, `$44B` | house of Rich |

## Under the King

- Bounty's inn is a trap: wine, dance, and a bill of a million. Fyda ends it (`FLAG_FYDA_HELPED`).
- Louis, drunk, confesses that he betrayed Storkolm (`FLAG_LOUIS_CONFESSED`) and names the Protect Bell, with which Royd lets Ark into Norfest.
- The chemist makes the Sleep Potion of a mushroom; it is ready when Ark knows the rules at the castle (`$061`). Molly in the forest knows the mushrooms.
- Simone tells of the thief White Wind.
- The guard of the toll gate stays until the King is dead.

## The King dies, the election

The King's dream at Storkolm (`Storkolm_KingSeesTheDeadScript`, `$06D`) leads back to the castle. In the night after it Meilin comes; Kumari calls for the geniuses in a dream (module `visions`), and Ark wakes to the news (`$072`, `FLAG_LOIRE_KING_DEAD`): from now on the gate is open.
Jean and Louis speak on the square, a box is set up, the villagers queue, and Ark's vote decides: Jean (`$081`) or Louis (`$082`). The next time that Ark is away the town changes (see the table in [README.md](README.md)).

## The geniuses (after Jean's election)

| Who | What Ark does | Flag |
|---|---|---|
| Matis | shows his painting to Rich, who buys it for 1000 gems, and reports | `$0DC` |
| Pierre | sits for the camera; it explodes twice, works the third time; the Camera | `$0E3` |
| winery | tries the wine, takes a bottle to Freedom | `$0D9` |
| Papilo's Marily | takes her clothes to Freedom | `$2A5` |

Then Marily has a shop of her own, Papilo has lost her workers, the winery is full of guests, and Rich hangs up the later pictures.

`Castle_RefillsBulbChestScript` closes the chest of the castle's pantry again when Ark has used up all bulbs.
