# Louran, the dead town

The town as it seems before: [louran.md](louran.md).

Module `louran_night`, bank D3. Maps `$1A4`-`$1D0`, from the moment when Ark wakes in the inn.

1. `$1AA`: Yomi wakes Ark (`$132` `FLAG_LOURAN_NIGHT_BEGAN`). In front of the inn the walking dead (`$142` `FLAG_LOURAN_DEAD_SEEN`).
2. `$1CD`: Ark hides from two of them behind a piece of furniture while they talk.
3. The Red Scarf (item `$34`): Yomi says what it is good for (`$143` `FLAG_SCARF_TALK`). Given to the dog Turbo in the cemetery it makes him lead (`$134` `FLAG_TURBO_HAS_SCARF`).
4. Turbo calls (`$144` `FLAG_TURBO_CALLED`), runs from corner to corner of the north side to the house of the mage (`$145` `FLAG_TURBO_REACHED_DOOR`), up through `$1CF` (`$146` `FLAG_TURBO_WENT_UP`) into Meilin's hiding place `$1D0` (`$147` `FLAG_TURBO_AT_MEILIN`).
5. Meilin has made the living Louran, a mirage. She takes her own shape and runs away (`$133` `FLAG_MEILIN_LEFT_LOURAN`). From now on Louran is a ruin.
6. Meihou apologizes and ends it (`$152` `FLAG_MIRAGE_LIFTED`).

The traveller Hedyn is met in the dead town (`$1B5` `FLAG_HEDYN_MET`), in the house of the mage, and once more in the ruin (`$1A2` `FLAG_HEDYN_AFTER_LOURAN`).

Barrels lie in the streets. They roll towards Ark when he comes near their row or column, and break at a wall.
