# The Great Lakes and the tower of the mermaids

The gift of the mermaids: [others.md](others.md).

Modules `great_lakes` (bank D1, maps `$21B`, `$23A`-`$24B`) and `mermaid_tower` (bank D3, maps `$21C`-`$225`).

- `$3B6`: somebody looks for the anchor under the lakes (item `$49`). Without it the current on `$23D` and `$247` carries the swimming Ark (table `GreatLakes_CurrentZones`).
- Bubbles on `$23A`, `$241` and `$247` carry him to a second place when he has item `$7E` (table `GreatLakes_BubbleTargets`).
- `$23D`: a shadow in the water and a voice (`$168` `FLAG_LAKE_SHADOW_SEEN`). `$243`: a wall that breaks at a hit (`$165` `FLAG_LAKE_WALL_BROKEN`).
- `$24B`: behind it a captive, there from `$1A1` on; saved with `$12B` `FLAG_LAKE_CAPTIVE_SAVED`, and back in Nirlake.
- Mermaid tower: the boat is gone, there is no way back until the last room `$220` is won (`$169` `FLAG_MERMAIDS_FREE`). The mermaids return. One of them, Nana, gives a ring for Servas (`$16A` `FLAG_RING_RECEIVED`).
- Servas waits for her in the cavern `$21B`. With the ring (item `$4A`) he learns what happened and goes to her (`$16B` `FLAG_SERVAS_GOT_RING`).
