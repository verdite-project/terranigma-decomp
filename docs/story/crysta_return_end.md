# Crysta at the end

The village at the beginning: [crysta.md](crysta.md).

## The return, module `crysta_return` (bank D7), the maps of the village (`$00A`, `$00B` and the houses)

1. The villagers greet Ark. After a talk with one of them he turns into a demon of light (`$197` `FLAG_VILLAGERS_CHANGED`), and all maps of the village lose their colours.
2. The Elder in his room goes out (`$199` `FLAG_ELDER_AT_GATE`), waits in the village (`$00A`) and tells what the people are (`$19A` `FLAG_ELDER_SHOWED_SKY`). A gate opens to Dark Gaia: map `$282` the first time, `$280` later.
3. After Dark Gaia (`$1B1`): Yomi takes leave, four lights come, Light Gaia grants a last day (`$1AC` `FLAG_LAST_DAY`). The blue door is whole again.

## The last day, module `crysta_last_day`

The same maps as in the first chapter (`$00C`-`$01B`), with other people. Nobody knows an Elder, a blue door or Magirocks.

1. Elle calls Ark out of his thoughts (`$1B2` `FLAG_ELLE_WOKE_ARK_LAST`).
2. In the room of the Elder he remembers (`$1B3` `FLAG_LAST_DAY_ROOM_SEEN`).
3. He goes to bed (`$00F`), Elle takes leave in the dream (`$1B4` `FLAG_LAST_DREAM`), and the ending starts on `$026`.
4. `$1F7`, Elle's house in Storkolm: somebody knocks at night.
