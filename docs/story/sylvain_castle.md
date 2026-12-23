# Sylvain Castle

Module `sylvain_castle`, bank D1. Maps `$1D5`-`$1EF`, `$276`, `$277`. The Queen is mad with grief for her three sons and keeps Columbus in the torture room `$1EC`.

## The four jewels

The portraits in the hall `$1D8` have no eyes (`$135` `FLAG_SYLVAIN_PORTRAITS_SEEN`). A poem in the library `$1DC` tells which jewel belongs to which man.

| Jewel | Place | Flag |
|---|---|---|
| Sapphire `$37` | fountain on `$1D6` | `$138` `FLAG_SAPPHIRE_TAKEN` |
| Black Opal `$38` | fireplace of the kitchen `$1E1` | `$139` `FLAG_BLACK_OPAL_TAKEN` |
| Ruby `$39` | chest on `$1E2`, beyond the chandeliers | chest |
| Topaz `$3A` | eye of the serpent on the tower wall `$1D7`; Yomi throws the hero across | `$13B` `FLAG_TOPAZ_TAKEN` |

With all four, `SylvainCastle_JewelSceneScript` sets them in; a winch turns on `$1D5` and the big chandelier comes down in the hall (`$16E` `FLAG_SYLVAIN_JEWELS_SET`).

## Other puzzles

- **Acid.** Moat and sewer are full of acid. On `$1ED` a stone serpent has a switch in its mouth; the hero has to put his hand in: `$153` `FLAG_SYLVAIN_ACID_GONE`.
- **Chandeliers.** Three winches on `$1E9` show a number of three digits; right is the year of Columbus's return, which a book in the library gives. Each winch has its flag: `$13C` `FLAG_WINCH1_RIGHT`, `$13D` `FLAG_WINCH2_RIGHT`, `$13E` `FLAG_WINCH3_RIGHT`. With all three right, the chandeliers on `$1E2` hang low enough to walk over, to the chest with the Ruby.
- **The ghost.** In the chapel `$1EA` four skeletons wake. After them a ghost asks to come along (`$149` `FLAG_SYLVAIN_GHOST_JOINED`) and follows the hero through the castle to `$1DB`, where it goes into a suit of armor and attacks. After that fight the stairs behind it appear (`$298` `FLAG_SYLVAIN_KNIGHT_BEATEN`).
- Two doors on the tower wall need the Tower Key (`$266`, `$267`). `$1EF` opens when its monsters are beaten (`$2C7` `FLAG_SYLVAIN_1EF_OPEN`).
- The chamber `$1E6`: a voice asks for its children; two souls tell of the Queen.

## End

In `$1EC` a voice welcomes the hero, and he fights the Queen, Bloody Mary, on `$276` and `$277` (`$163` `FLAG_BLOODY_MARY_BEATEN`). Columbus thanks him and goes with him to Litz (`$396`).
