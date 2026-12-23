# Hole, Portal and the five towers

Modules `underworld`, `towers` and `revival`, banks D0 and D3. Maps `$127` Hole, `$201` the way between the worlds, `$128` Portal, `$129` titles of the chapters, `$100`-`$106` Tower 1, `$107`-`$10C` Tower 2, `$10E`-`$113` Tower 3, `$115`-`$11B` Tower 4, `$11C`-`$123` Tower 5, `$106` the shrine on top of each, `$094` the wall of writing.

## The towers

Every gate asks for the tower before it (flag `$100` + parameter, `Tower_GateScript`); at Tower 1 a face questions the hero first (`$115` `FLAG_TOWER1_GATE_SPOKE`). At the end of each tower a door opens to the shrine. `Tower_StarShrineScript` finds out from the map before which continent comes back, and world map scene 7 sets the flag of the tower.

| Tower | Way | Trial at the end |
|---|---|---|
| 1 | `$101` beat all monsters (`$280` `FLAG_TOWER1_DOOR1_OPEN`); `$102` a wandering soul opens the way (`$10B` `FLAG_TOWER1_SOUL1_MET`, `$282` `FLAG_TOWER1_DOOR2_OPEN`) | four Huballs, `$114` `FLAG_TOWER1_TRIAL_DONE` |
| 2 | `$108` push two statues aside (`$284` `FLAG_TOWER2_STATUE_LEFT`, `$285` `FLAG_TOWER2_STATUE_RIGHT`); `$109` two switches (`$28C` `FLAG_TOWER2_109_OPEN`); `$10A` four switches, two of them behind statues (`$28E` `FLAG_TOWER2_10A_OPEN`); `$10B` push both statues outwards (`$290` `FLAG_TOWER2_10B_OPEN`), the wrong side brings Huballs; `$10C` hit the switch on the island | none, the guardian only talks: `$117` `FLAG_TOWER2_GUARDIAN_MET` |
| 3 | `$10F` floor plates that slide in or break away; `$110` levers for four plates that rise and sink, spears in the walls; `$111` stairs (`$111` `FLAG_TOWER3_STAIRS_111`); `$112` two levers: stairs and eight Huballs (`$112` `FLAG_TOWER3_STAIRS_112`) | monsters of the hall `$113`: `$11A` `FLAG_TOWER3_TRIAL_DONE` |
| 4 | `$118` three Cadets (`$11C` `FLAG_TOWER4_CADETS_BEATEN`) | the guardian's show on `$11B`: `$11D` `FLAG_TOWER4_SHOW_SEEN` |
| 5 | `$11D` the guardian's orb: only one who wears Elle's Cape throws it back (`$19B` `FLAG_TOWER5_ORB_REFLECTED`) | Shadowkeeper on `$123` |

Souls with a hint sit in things that break: `$10B` `FLAG_TOWER1_SOUL1_MET`, `$113` `FLAG_TOWER1_SOUL2_MET`, `$116` `FLAG_TOWER2_SOUL1_MET`, `$118` `FLAG_TOWER2_SOUL2_MET`, `$11B` `FLAG_TOWER4_SOUL_MET`. After `$196` `FLAG_BERUGA_DEAD` all gates stay closed.

## To the surface

1. The Elder waits at the Hole. He lets the hero jump only after the farewell to Elle (`$247`).
2. `$201`: a fall through a spiral in mode 7, then `$129` with the title of the chapter. The same script shows all four titles (`$06F` `FLAG_CHAPTER2_SHOWN`, `$070` `FLAG_CHAPTER3_SHOWN`, `$186`).
3. Portal: the hero wakes in the red desert (`$15D` `FLAG_PORTAL_WAKE_SHOWN`), Yomi explains (`$19D` `FLAG_PORTAL_YOMI_SPOKE`).

Later: after `$2AF` the hero comes back to an empty Hole (`$198` `FLAG_HOLE_LATE_RETURN`); the Elder is then at the Portal, and the way down opens there (`$1AF` `FLAG_ELDER_AT_PORTAL_MET`, `Portal_ElderScript`).

## The end of chapter 2

After Dark Morph (see [eklemata.md](eklemata.md)) flower, yak, bird, a small animal and a Huball pass the wall on `$094`, each calls the next with the flags `$001`-`$00B`; the hero comes last and lies down. Then the title of chapter 3.
