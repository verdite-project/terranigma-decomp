# Evegreen and the cave of Ra Tree

Modules `evergreen` (bank D6), `ra_tree_cave` and `souls` (bank D7), two unused scripts among them. Monsters of the cave: [monsters.md](monsters.md).

Plants, birds and animals talk to Ark until `$161` `FLAG_DARK_MORPH_BEATEN`; after it their texts are only dots.

## The cave, maps `$12D`-`$140`

1. `$12F`: Ark wonders at the place (`$121` `FLAG_RA_CAVE_SEEN`). `$132`: he can fall in from above.
2. Plants give advice. One on `$13E` gives the Ra Dewdrop (item `$3F`).
3. `$137`: with all monsters beaten a wall breaks (`$29A` `FLAG_RA_CAVE_137_OPEN`).
4. A soul goes ahead (`$713` `FLAG_SOUL_LEADS`) and is freed on `$139` (`$1A0` `FLAG_LILY_SAVED`); then Lily blooms on `$13B` and makes a step in the water.
5. `$13B` with the Giant Leaves (item `$7C`): Yomi mocks the hero who cannot swim (`$19C` `FLAG_YOMI_ABOUT_SWIMMING`).
6. `$140`: Parasite. After the fight the return place is Evegreen, and map `$007` shows how the plants come back (`$15E` `FLAG_PLANTS_BACK`).

## Evegreen, maps `$046`-`$048`

1. `$046`: a voice calls three times on the way up (`$038` `FLAG_VOICES_HEARD`).
2. `$047`: all is dark until light falls on Ra Tree (`$039` `FLAG_RA_TREE_LIT`); then the plants flicker into sight.
3. Ra Tree gives the GrassPin (item `$0B`, `$03A` `FLAG_GRASS_PIN_GIVEN`, `$293` `FLAG_RA_TREE_TALK`) if there is room for it. After `$15F` `FLAG_BIRDS_BACK` the hero can rest there.
4. Others: a plant that throws a fruit to eat, one that sings, one that barks, one that hides, one that complains when it is trodden on.

A plant in Guiana (`$208`) shows the way to Ra Tree.
