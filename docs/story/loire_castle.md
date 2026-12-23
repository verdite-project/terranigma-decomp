# Loire Castle

The town: [loire.md](loire.md).

Module `loire_castle`, bank D4. Maps `$09C`-`$0BB`.

1. The King looks for somebody who makes the Princess speak. The gossip of the dining hall (`$059` `FLAG_KING_GOSSIP_HEARD`) tells it, the guard in front of the lounge asks who wants to marry her (`$05A` `FLAG_GROOM_CANDIDATE`).
2. Royd sits among the candidates; after a talk with him the guard calls them (`$060` `FLAG_CANDIDATES_CALLED`).
3. Audience: greet the King (`$0E8` `FLAG_KING_GREETED`), see that the Princess does not answer (`$063` `FLAG_PRINCESS_MET`), then the butler gives the task (`$061` `FLAG_GROOM_TASK_TAKEN`).
4. In the jail a thief asks for the key (`$066` `FLAG_JAIL_KEY_PROMISED`). The Sleep Potion in the pot of the cook (`$065` `FLAG_CASTLE_DRUGGED`) sends the castle to sleep; that night lasts until `$148` `FLAG_PORTRAIT_FOUND`. Then the key is in the pocket of the sleeping guard (`$068` `FLAG_JAIL_KEY_TAKEN`); the thief goes (`$069` `FLAG_THIEF_FREED`).
5. That night the Princess walks in the corridor `$0B1` (`$075` `FLAG_NIGHT_PRINCESS_MET`, `$06A` `FLAG_NIGHT_PRINCESS_LEFT`). The sleeping King says that nobody shall touch the statue in his bedroom; it can be pushed.
6. The portrait from Storkolm (`$148` `FLAG_PORTRAIT_FOUND`, [norfest_storkolm.md](norfest_storkolm.md)): Meilin takes it back (`$06B` `FLAG_MEILIN_HAS_PORTRAIT`); the King hears the report, and `$204` shows the memory of the Princess. She remembers, the audience is over (`$06E` `FLAG_AUDIENCE_OVER`). Meilin meets Ark once more (`$071` `FLAG_MEILIN_AFTER_AUDIENCE`).

All persons who sleep in the night share `LoireCastle_SleepingPerson` and its variants.
