# Fights

Module `battle`: how a blow becomes a number on the screen, the player's values, experience and level, the status display, what items do, and the scripts of the spells. Every routine has a header; `python tools/show.py <name>` prints it.
The tables of numbers are text files for editing: [formats/stats.md](formats/stats.md). Actors, their flags and the passes are in [engine.md](engine.md), the screens of the spells in [scene.md](scene.md#screens-of-the-spells).

| File | Range | Holds |
|---|---|---|
| `menu_marks`, `player_palette` | C5:D197-D316 | marks on what is worn and on better or worse, for the menus and the shop; palette of the player by armour |
| `hits` | C5:D316-D7EF | once a frame: who hits whom, parrying, the blow |
| `spell_hits` | C5:D7EF-D9A4 | what each spell does to an enemy |
| `damage` | C5:D9A4-E0D5 | the formulas; `Ailment_Rows` |
| `after_hit` | C5:E0D5-E5F4 | thrown back, life running out, death, coins |
| `number_sprites` | C5:E5F4-E7AE | numbers that rise from the actors |
| `status_display` | C5:E7AE-F3B1 | level, item, life, money, icons |
| `level` | C5:F3B1-F6D6 | experience, level, values of the player, `Bonus_Rows` |
| `hit_boxes` | C5:F6D6-FA27 | boxes, sides, parry directions |
| `map_extras` | CD:B841-B92A | pictures and values of single maps, places for `COP_CHANGE_MAP_BY_TABLE` |
| `stats` | CD:B92A-C6FD | levels, equipment, spells, monsters |
| `item_use`, `item_poses` | CD:C6FD-D95A, CD:FF3C-FF64 | what each item does, from the button and from the menu |
| `spell_menu`, `spell_poses` | CD:D95A-DEF3 | choice of a spell over the map, poses of the player |
| `spells_attack`, `spells_help` | CD:DEF3-FF3C | scripts of the spells 1-10 and 11-15 |

## From the blow to the number

1. The attack script of the player (bank $84) sets the animation, `attackKind` and `playerAttackTypes`. The frame of the animation has three boxes (`Box`): body, attack, hit box. A frame without an attack box hits nobody.
2. `Hits_TestPlayerSide` runs once a frame: every actor of `drawList` with `AF_PLAYER_SIDE` against every `AF_ENEMY` on the same level of the map (an attacker with a negative level hits all) whose `stunTimer` is 0. `Hits_TestEnemies` is
   the counterpart; it uses the attack box of the enemy also when the enemy only touches the player (attack 0), and a player 16 pixels up in the air is not hit.
3. **Parry**: an attack with `AF_PARRYABLE` against a target with `AF_PARRIES` that looks the right way (`Hit_ParryFacings`) stops the attacker for 16 frames, or 8 when it is an enemy, and pushes the target 2 pixels. No damage.
4. **Damage** (`Hit_Enemy`, `Hit_PlayerSide`): the formulas below, in the order attack, defence, attack kind and elements, ailment and critical hit, variation. At most 9999. `Damage_SubtractLife` takes it from the life.
5. **Number**: `COP` $77 makes an actor that shows `ActorWork::counter` with `NumberSprite_Draw`. Grey for a blow against an enemy, another colour for a critical one, another against the player; a sign in front when it heals.
6. **Afterwards**: an enemy cannot be hit for 16 frames, nor the other parts of its family; `Hurt_EnemyScript` throws it away from the side of the attacker. The player cannot be hit for 200 frames. `Hit_AfterDamage` starts the script for a hit
   (`EV_HIT`), or, with no life left, adds the experience and starts the death (`EV_DEATH`, else `Death_EnemyScript`: cloud and perhaps a coin).
   An actor with `AF2_NO_DAMAGE` is only thrown, one with `AF2_NO_KNOCKBACK` only loses life.

In spell frames `Hits_TestSpell` takes the place of both tests: `spellActor`, or the whole screen, against all enemies on all levels. `SpellHit_OfSpell` has a routine for each spell.

## Formulas

All divisions drop the rest. "Level", "luck" and so on without a word before them are those of the actor that is named. The names of the numbers are those of the text files.

### Attack

| Attacker | Damage | Smallest base |
|---|---|---|
| player, weapon | (level + 7) * strength / 8 + attack of the weapon | attack of the weapon |
| player, spell | (level + 7) * luck / 8 + power of the spell | power of the spell |
| other actor on the player's side | (its level + 7) * its power / 8 | 0 |
| monster | (its level + 7) * power of this attack / 8 | - |

At least 1 on the player's side. `AIL_WEAK` halves the strength.

### Defence

| Target | Taken away | When nothing is left |
|---|---|---|
| monster, weapon or helper | (its level + 11) * its defence / 12 | smallest base / 32 + 1 |
| monster, spell | (its level + 11) * its luck / 12 | the same |
| player | defence of the armour + (level + 7) * defence / 12 | level of the monster / 4 + 1 |

`AIL_DEFENSELESS` halves the player's defence, not that of the armour. So the luck of a monster is its defence against spells, and the luck of the player the strength of the spells.

### Way of the attack

With q = damage / 4 + 1, for the player only:

| `attackKind` | Bit of `playerAttackTypes` | How | Damage |
|---|---|---|---|
| 0 | none | single blow, also while walking | as it is |
| 1 | `rapid` $8000 | A again and again | - q |
| 2 | `jump` $4000 | in a jump | + q |
| 3 | `dash` $1000 | while running, or again after the landing | + 2q |
| 4 | `dashjump` $2000, `dash` for the landing | in a jump out of running | + damage / 2 + 2q |

`python tools/game/hits.py --kinds` presses the buttons and prints what the two cells become.

### Elements and attack types

A word of an attack has flags in bits 15-11: fire, ice, thunder, earth, light, or, when bit 10 is set, the five attack types. A resistance or weakness has the same flags and a degree of two bits for each: bits 0-1 for bit 15, up to 8-9 for bit 11.
**Only the highest flag that both have counts.** H is half of the damage before this step.

| Degree | Resistance | Weakness |
|---|---|---|
| 0 | no damage at all | as usual, and the test ends |
| 1 | damage / 2 | + H |
| 2, 3 | damage / 4 | + 2H |

The elements of the weapon, spell or attack are tested first, resistance before weakness; then for the player's weapon the types of the attack in the same way. A weakness of degree 0 in the elements ends both. If no weakness ended the test
and the monster has a weakness with all degrees 0 and flags set, it takes **no damage**: such a monster can be harmed only in that way. At least 1 otherwise. The touch of a monster has no elements.
A blow that is resisted completely heals the monster by life / 16 when both share fire, ice or thunder (`Hit_HealEnemy`).

### Ailments

An attack of a monster names a row of `Ailment_Rows`. It happens in n of 32 cases, n = chance of the attack + 8 - luck of the player, at least 4. Not when the armour prevents it (`Armor_PreventedAilments`), nor when an ailment of
`not-with` is there. A hit that does it also ends sleep and burning. Each ailment has a timer in `ailmentTimers`; 0 at the start means that it stays until it is healed. `Ailments_EndOnMapChange` ends those that do not last.

### Critical hits

The row `critical` (offset $68) and every weapon: n of 128 cases, n = luck of the player, or chance of the attack, + 8 - luck of the target, at least 4. The damage is doubled. Spells have none.

### Variation

By `frameCounter`: bit 3 clear, nothing. Else a quarter of the damage (bit 2 set) or an eighth, at least 1, is taken away (bit 8 set) or added. At least 1 is left.

### Experience and level

- `Experience_Add`: experience of the monster, both BCD, at most 999999. `Level_TestExperience` asks in every frame whether the row of the next level is reached and starts `Level_UpScript`; one level at a time.
- **Gain** = difference of two rows of `Level_Rows` for life, strength, defence and luck. The life the player has rises by the same number.
- `Player_ComputeStats`: value = base value + bonus of weapon and armour. Highest life 1-999, luck at least 1, strength and defence at least 0. The base values (`baseLife`, `baseLuck`, `baseStrength`, `baseDefense`) are what levels and potions raise.
- The bulbs give 20, 70 and 150 points of life, one a frame through `pendingLife`. Two weapons, $9C and $81, give a point every 64 or 256 frames on maps with fights while `weaponsHealAllowed` is not 0.

### Checked in runs

`python tools/game/hits.py --workers 4` (about 3 minutes; `mkstate.py` first) plays the fights with eight weapons, the maps of the eight strong enemies and the defeat from `extra.jsonl`, and jobs of its own: 15 spells, higher levels, resisting armour, halved values,
the ways to attack, rises of the level, six pairs of equipment. It notes the values at the entry of each routine above and compares the result with the formulas, written a second time in the script. It prints for each the number of results and how many differ (none), how often each kind
of attack hit. The line `cases:` says how often each case came up; what is not in it was only read: resistance and weakness of degree 1 in the elements, a monster that only its weakness harms, armour that prevents an ailment. Also only read: healing by a resisted element, coins, and that the life of the player rises with the level.

## RAM

`db/modules/battle/ram.txt` has the list. The cells to look at in a run:

| Address | Holds |
|---|---|
| 7E:064E-066B | the player as a `Monster` record: resistance of the armour, level `$0656`, highest life `$0657`, attack and defence of the equipment `$0659`, `$065B`, life `$065D`, defence `$065F`, luck `$0661`, strength `$0662`, elements of the weapon `$0664`, chance and spell strength `$0666`, spell power and elements `$0667`, `$0669` |
| 7E:066C, 0670 | `playerAilments`, and its timers: that of bit 15 at 7E:0672, one word for each lower bit behind it |
| 7E:066E | `playerAttackTypes` |
| 7E:0690 | `experience`, 3 bytes BCD |
| 7E:0698-06A3 | bonus of life and luck, base values |
| 7E:000E, 0012, 0014, 0016, 0018 | during a hit: `damage`, the number, BCD, `ailmentRow`, `minimumBase` or `isCritical` |
| 7E:00C9, 00CB | `attacker`, `target` |
| 7F:1020, 1022, 102A, 102C + actor | `stunTimer`, `statRecord` (bank $8D), `hp`, `attackKind` |
| 7F:0CA2-0CBD | what the status display shows |
| 7F:8080 | `ownedSpells`: spell and number |

A monster gets its record when its graphics are loaded (`Gfx_LoadFrames`, from the byte behind the address of the frames) or by `COP_SET_STATS`; with bit 7 of the operand it keeps its life.

## Spells

A spell is chosen over the map (`SpellMenu_Script`) or in the box (85:A1D3, `SpellMenu_CastScript`). `Spell_IsForbiddenHere` and `Spell_IsUseless` can refuse it. `SpellMenu_Cast` takes one from the inventory and starts the script for the
controller of the player. What it shows was seen in runs: `python tools/game/hits.py --only spell_ --shots 30`, pictures in `build/emu/hits/spell_<n>`.

| No. | Item | Element | Script |
|---|---|---|---|
| 1 | Fire | fire | stream of 64 flames, one every 4 frames, turned with the arrow keys |
| 2 | Pyro | fire | own screen: stars, a rising sun, falling flames; whole screen |
| 3 | Ice | ice | one missile with sparks at its sides, up to a wall |
| 4 | Snow | ice | own screen: storm of ice needles; whole screen |
| 5 | Zap | thunder | `AIL_SHIELD` for 900 frames; a blow of the weapon throws a missile |
| 6 | Boom | thunder | own screen: nine strokes of lightning; whole screen |
| 7 | Geo | earth | the picture shakes for 180 frames; enemies on the ground stand still for 480 |
| 8 | Sky | earth | own screen: glowing ground in a round window |
| 9 | Ray | light | one missile through walls, on all levels |
| 10 | Elec | light | own screen: balls of light, then a window of light |
| 11 | Grass pin | - | tree; all life back |
| 12 | Wind pin | - | birds; ends the lasting ailments |
| 13 | Bone pin | - | two hands; out of the dungeon to `returnMap2` |
| 14 | Horn pin | - | two dragons; sets `AIL_SPELL14` for 600 frames, which does nothing (see the defects) |
| 15 | Water pin | - | two knights; the player cannot be hit for 660 frames |

- **Spells 2, 4, 6, 8, 10** harm through `Hits_TestSpell` while `activeSpell` is on; 1, 3, 9 and the missile of 5 are actors with attack kind 1, which is the entry of the spell in the player's record, and hit like a weapon.
- **Bank $8F**: the scripts at CF:BCxx-C5xx (module `enemy`) are not spells of the player. They belong to the last enemy (map 281): it loads the pictures of spell 5 for its own missiles, changes its record with `COP_SET_STATS`, keeping its life, and ends the player's `AIL_SHIELD`.

## Status display

`Status_DrawFrame` puts the frame into `windowMap` in one of four layouts (`statusLayout`, buttons L and R); `Status_Update` compares the values with those shown and draws only what changed. Rows of the money and of a new layout go to VRAM one
per frame. The coin turns while money is counted. The icon of the strongest lasting ailment takes the place of the level, with the seconds of the timer below. `MAPF_NO_STATUS` leaves the display out, `MAPF_NO_ICONS` the icons, and `MAPF_IN_MENU` takes the icons from other tiles.

## On moved ROMs

`python tools/emu/movedcheck.py build/battle-moved --list tools/emu/joblists/spells.jsonl` plays the 15 spells, cast with the button (`inputs/cast.inp`), on both moved ROMs. The items, fights, strong enemies and the defeat are in `extra.jsonl`.
With the bytes moved apart (pad) every channel of every spell, item and fight is the same. With the pieces in another order (rot) there are differences in video RAM that come from reading over an end, and are not on the screen:

- Spell 2: the row behind the map (see the defects).
- Items and fights: the sheet `Extra_TilesE2C000`, streamed from bank $A2, reaches to the end of the bank. The lower half of a picture at A2:FE00-FFFF is read from A2:0000 on, which is work RAM; in the moved ROM the sheet lies elsewhere.

## Defects of the original

- **Spell 14 has no effect.** Its description promises a shield against special attacks, but `AIL_SPELL14` stands in no `not-with` of `Ailment_Rows` that a monster uses, and the only code that tests it is `Spell_IsUseless`, which refuses a second one.
  `hits.py` (job `ways_horn`) sees ailments begin while it is set. To repair it by an edit: add `spell14` to `not-with` in `ailments.txt`.
- **Variation twice as large** (C5:DEDF): LSR of the high word is followed by ROL of the low word, where ROR would divide. The damage is doubled before the three shifts, so a hit changes by 1/4 or 1/8 instead of 1/8 or 1/16.
- C5:F5BE tests bit $0400 of memory (`bit $0400`) where the immediate value is meant, so which of the two resistance words the armour fills depends on the last word of `drawHeads`.
- An ailment row of $68 (critical) of a monster also writes 0 to the timer $068A when the first roll succeeds; row $70 would use the timer $068C.
- A monster that hits a companion which has a record takes the word of its money for the armour (C5:DFA3 reads offset $0D).
- `Hurt_PlayerSideScript` (C5:E191) returns to the saved script without the DEC that `Hurt_EnemyScript` has.
- `SpellHit_UnlessResisted` works out the weakness and does not use it; spell 8 ignores that an enemy takes no harm; for spell 7 a weakness of degree 0 also stops enemies that are not on the ground.
- `ItemUse_AtOnceScript` (CD:C6FD) lets the items $10-$2F through, as the menu does (C5:AF34), but `ItemUse_AtOnceCode` ends with $1A: an item $1B-$2F, none of which has a use, would jump to an address made of code.
- The row of tiles that `Spell_BuildRow` (module `screen`) fetches ahead is not brought back into the map: at the end of the way of spell 2 it is row 64 of 64, the 64 bytes behind the map. It is never on the screen.
- Never reached: C5:D800-D807, ECB9-ECC4, ECDD-ECEE, ED8F-ED9D, CD:F900-F95C, and the items without a use (`ItemUse_Unused..`).
- `mapExtraValues` (7E:098A) and `mapExtraPictures` are filled and not read; `spellLuck` and the count of the family neither.

## Open

- Rows of `Bonus_Rows` and records that no item and no map uses are in the text files; whether a script reaches them is not proved.
