# Eklemata

Module `eklemata`, bank D0. Maps `$172`-`$18B`. Snow plants on `$172`, `$189`, `$18A` talk until `$161` `FLAG_DARK_MORPH_BEATEN`.

1. `$18A`: hot spring (`$1A7` `FLAG_HOT_SPRING_FOUND`, Yomi explains). A hurt Yeti sits in it. The Snowgrass beside it gives a leaf (item `$33`); used on the Yeti it heals it (`$12F` `FLAG_YETI_HEALED`).
2. `$173`: the healed Yeti throws the hero over the gap, in both directions.
3. `$17F`: two ice slides carry the hero against a wall; the shock brings ice down and opens a way (`$294` `FLAG_EKLEMATA_ICE_LEFT`, `$295` `FLAG_EKLEMATA_ICE_RIGHT`). `$17C`: a slope that carries him upwards.
4. `$178`: the avalanche. It buries the hero, and he wakes in the cave `$187`. On `$174` it has filled a hole (`$1B8` `FLAG_EKLEMATA_LAKE_FILLED`).
5. The mountain goat in the cave: talk `$297` `FLAG_GOAT_CAVE_TALKED`, her dead husband, the night (`$16C` `FLAG_GOAT_CAVE_NIGHT_OVER`). In the morning she offers him the husband as food; he cannot. She breaks the ice with her horns (`$29C` `FLAG_GOAT_CAVE_OPEN`).
6. `$188`: she cannot climb out and sends him on (`$16D` `FLAG_GOAT_FAREWELL`). After `$161` `FLAG_DARK_MORPH_BEATEN` a second body lies in the cave.
7. `$18B`: Dark Morph. When only one monster is left, the fight is won: `$161` `FLAG_DARK_MORPH_BEATEN`. Mankind comes back, and plants and animals no longer talk (`COP_SET_TALK_TEXT` with this flag in many scripts).

The scene that follows is in [towers.md](towers.md).
