# Norfest and Storkolm

Module `norfest`, bank D1. Maps `$190`-`$19B` the wood, `$1F4` Storkolm, `$1F5`-`$1FB` its houses, `$19F` the hero torn down by wolves.

## Way

1. The wood is a maze. With the Protect Bell (item `$36`) selected, it rings when the hero comes into `$190`-`$195` by the right way.
2. `$198`: a figure runs after the hero (`$13F` `FLAG_NORFEST_FIGURE_SEEN`). `$19A`: he feels followed (`$299` `FLAG_NORFEST_FOLLOWED`).
3. `$19B`: a scream; three beasts around Meilin. When they are dead she comes along (`$141` `FLAG_MEILIN_JOINED`) and follows on all maps of the wood and of Storkolm.
4. Storkolm looks like Crysta, but it is dead (`$140` `FLAG_STORKOLM_ENTERED`). Six wolves come. Whoever goes into the middle of the green is torn down and wakes on `$19F`; who stays away sees them leave (`$19F` `FLAG_WOLVES_GONE`).
5. `$1F5`: with the portrait of the Princess's family (item `$3B`) Meilin speaks (`$148` `FLAG_PORTRAIT_FOUND`). At the lower edge the two part (`$1B7` `FLAG_STORKOLM_LEFT`), and the hero goes back to the castle ([loire_castle.md](loire_castle.md)).

## Later

- After `$186` a bird brings a letter of Meihou (`$1B0` `FLAG_MEIHOU_LETTER_READ`).
- The house `$1F9` is where the hero is born again: [rebirth.md](rebirth.md).
