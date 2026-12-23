# Enemies and bosses

Module `enemy`, banks CE:8000-FFFF and CF:8000-FFFF (they run as $8E and $8F), and D8:BAEA-E3B4, which [story/monsters.md](story/monsters.md) describes: the scripts that move the enemies and bosses, one file for each. Each entry has a header: `python tools/show.py <name>` prints it, `python tools/show.py --unnamed enemy` prints 0.
How an actor and its script work is in [engine.md](engine.md) and [actors-spawn.md](actors-spawn.md), what a hit does in [battle.md](battle.md), the numbers of a monster in [formats/stats.md](formats/stats.md), the side of the player in [player.md](player.md).

```
python tools/game/enemies.py              # each script in the actor lists of the maps: monster numbers, graphics sets, maps
python tools/game/enemies.py --files      # the same for each file: the columns "monster" and "maps" of the tables below
python tools/game/enemies.py --stats      # who calls COP_SET_STATS with which monster
python tools/game/bosses.py --missing     # plays the fights with the bosses and prints which routines ran
```

## Names

A `*` marks a name that the game itself gives in a message or in the text after the fight. The others say what is seen in a run; they are ours. "Monster" is the number in `assets/stats/monsters.txt`; `COP_SET_STATS` may change it during the fight.
Unused scripts, with a header that no actor list and no script names, have `Unused` in their name or say so in the header.

| File | Look | Monster | Maps | What it does |
|---|---|---|---|---|
| `douma` | Douma*, a big frog | 20 43 | 162 167 16A 16B 23B 242 249 | walks at random, spits in line with the player; a hit or death makes it breathe out |
| `sand_mound` | mound of ribs in a whirl of sand | 16 | 147 148 149 14B 14C 214 215 | comes up, throws lumps; one becomes a whirl that pulls the player in |
| `quaker` | Quaker*, a face of stone; mini quaker* | 1 11 42 | 150 152 153 155 156 158 17F 181 | falls or jumps, the ground shakes; the small one hides in the ground |
| `crested_bird` | bird with a golden crest | 15 | 145 149 14E 151 152 153 20D 213 216 | hops about near the player; a hit makes it throw feathers |
| `yeti` | Yeti* | 26 | 189 | wanders; after a hit it turns red, hunts the player, holds and throws the player |
| `rakshaki` | Rakshaki* with a trident | 27 78 | 175 176 179 17A 17B 17F 181 183 185 | answers to where the player looks: dash, step back, stab |
| `orbit_chain` | head with a chain of eight parts | - | - | unused; circles in an eight beside the player |
| `flame_mage` | mage in a robe | 81 82 | 196 199 19A 19B 19F 1A0 24E 254 | flames; lies down when hit |
| `basilisk` | Basilisk*, a large lizard | 12 13 | 1A7 20C | bites, squeezes the player |
| `lizard` | green lizard | 44 45 | 15E 161 163 165 168 | the Basilisk without the squeeze |
| `flail_knight` | knight in golden armour, ball on a chain | 38 | 1D8 1E3 1F0 | throws the ball at a player in line; eight unused statues that come alive |
| `shield_knight` | dark knight with a shield | 39 | 1DD 1EF 1F2 | the same, steps back behind the shield after a hit; eight unused statues |
| `knight_weapons` | helper that throws weapons | 2 | 1DB | three in a row from one of six places |
| `dodging_knight` | knight that dodges | - | - | started by an event script (D1:9368) |
| `pupila` | Pupila*, an eye on tentacles | 46 47 | 23D 23F 240 245 247 248 27C | closed: no harm, throws back; opens when the player looks away |
| `sabredog` | Sabredog*, a wolf | 24 25 | 172 174 175 176 179 17A 190 191 192 193 194 197 19C 19E | bites; howls and calls others |
| `chonchon` | Chonchon*, a flying head | 28 | 1A5 1A7 1A8 | scatters dust |
| `skeleton` | skeleton | 33 | 1D9 1DA 1DC 1DF 1E0 1E1 1E6 1E7 1ED 1EE 1F1 | throws bones; one lies as a heap until flag 1 |
| `blood_skeleton` | Blood skeleton* | 34 | 1DC 1DE | falls apart when hit without harm |
| `bat` | small bat | 36 37 | 191 193 194 196 197 19B 19C 19D 1EB | flutters, hunts |
| `borfes` | Borfes*, a small man | 31 97 | 148 14A 14B 1B9 1BC 1BE 1BF 1C9 1CF 1D1 | curls up and spins; the flurry |
| `slime` | Slime* | 49 50 51 95 | 17E 180 183 186 23C 23E 243 24A 24E 251 | blows; splits into four small ones |
| `lobber` | Lobber*, a thief | 53 | 24F | its jump steals money |
| `spike_head` | head with spikes in a heap | 32 77 | 1A4 1A5 1A7 1A8 | comes as a heap that takes no harm, bites or jumps out |
| `water_serpent` | serpent under water | 48 | 23A 23D 247 | swims unseen, leaps out of the water as a head and seven parts |
| `maduu` | Maduu*, armour with a ghost in it | 29 | 1B8 1C1 1C4 1CA 1D4 | strides at the player, heals enemies; its ghost carries the player to another map |
| `centipede` | red centipede | 41 | 198 | leaps between two stumps |
| `chakra` | Chakra*, a spider | 35 76 | 1D9 1DA 1DC 1DF 1E4 1EB 1F1 27C | lunges; one kind hangs on a thread and falls |
| `armored_giant` | giant in green armour | 64 80 98 | 006 255 264 267 269 26C 28F | shock wave in line with the player; strikes back at once after a hit without harm |
| `robot` | robot in the shape of a man | 75 | 228 22E 262 263 265 26B | rushes forward with a blow and after-images |
| `security_ball` | floating ball of the security system | 58 94 | 253 254 28D 28E | wakes up within $60 pixels, message |
| `cube` | cube | 59 | 22E 25E 266 | moves on a straight way, swallows the player |
| `miserly_ghost` | ghost of a miser | 29 | 3C7 | five hits; ten speeches |
| `ship_ghost` | ghosts of a ship | 29 | 3AD | three hits on the real one; fakes and a swarm |
| `cally_fish` | fish | 57 | 21E 21F | darts at the player or spits a bubble |
| `cally_pair` | large fish | 57 | 220 | circles, blows bubbles, bites; two helpers that take no harm ram the player |
| `watcher` | The Watcher* | 56 | 1EC | find the real one three times |
| `doll` | Doll* | 56 | 276 | the player must not move while it looks; ends in Bloody Mary |
| `zombie` | zombie | 30 | 1A4 1A5 1A6 1A9 1AB 1AC 1AE 1B0 1B1 1B3 1B4 1B6 1BA 1BD and 9 more | throws its head; one kind goes on without it; seven unused entries |

| File | Boss | Monster | Map |
|---|---|---|---|
| `shadowkeeper_room` | Shadowkeeper*: the room only | - | 123 |
| `parasite` | Parasite* | 19 61 71 | 140 |
| `parasite_room` | Parasite*: gas, sleep, palettes | - | 140 |
| `dark_twins` | Dark Twins*, green birds | 62 | 14D |
| `storm_master` | Storm Master*, first form | 63 | 16F |
| `storm_master_giant` | Storm Master*, second form | 66 | 170 |
| `dark_morph` | Dark Morph*: yeti, mage, bats | 26 73 | 18B |
| `hitoderon` | Hitoderon*, starfish; Gossie* | 68 | 24C |
| `bloody_mary` | Bloody Mary* | 67 | 277 |
| `dark_gaia` | Dark Gaia*, first form | 64 | 280 |
| `dark_gaia_final` | Dark Gaia*, last form | 65 | 281 |

`boss_shared` has the explosions of dying bosses, `boss_report` the report of a boss's death, `player_state` a test that several share. The fights of the towers and the war machine are in the module `foes` (below); the others stand with the scripts of their maps (banks D0-D8).

## The towers and the war machine: module `foes`

Bank D9:8000-C2AE, runs as $99. Names, headers and patterns as in `enemy`.

| File | Look | Monster | Maps | What it does |
|---|---|---|---|---|
| `huball` | Huball*, a round head: purple | 1 | 049 101 102 103 104 108 109 | hops about, does not look for the player |
| | the same, rolling | 1 22 | 10A 10F 110 112 | rolls at the player |
| | red | 22 | 116 117 119 11A | rolls as soon as it sees the player |
| `flare` | a star of flames | 2 | 102 108 109 10A 12B | hidden until the player is near; four shots at once |
| | the stronger one | 2 | 10F 111 112 116 117 119 11E 12B 214 215 | the shots one after the other |
| | a spark in the ice | 41 | 195 19A 19D 19E 19F | several lie together and fly at the player |
| `cadet` | Cadet*, a mage with a pointed hat | 3 | 109 10A 111 112 117 118 119 11F | walks about and casts at the player |
| `guardner` | Guardner*, a ghostly face on the wall | 4 | 110 111 116 117 119 11A 120 | its breath puts the player to sleep |
| `high_cadet` | High Cadet*, three of them | - | 113 | a hit decides by chance whether that was the real one; three times ends the trial |
| `huball_troupe` | eight dancing Huballs, golden | 22 | 11B | hidden manager; `spawnParam` = how many are left |
| `guardian` | the Guardian*, no enemy | - | 122 | speaks before the last fight and is gone afterwards (`FLAG_GUARDIAN_MET`) |
| `shadowkeeper` | Shadowkeeper*, a spider with claws and a tail | 60 | 123 | see [Bosses](#bosses) |
| `war_machine` | a machine on three feet; the game gives no name | 69 70 | 231 | see [Bosses](#bosses) |
| `snow_layers` | no enemy: the task that splits the layers of map 173 | - | 173 | |

## Common patterns

The names mean the same everywhere.

| Name | Meaning |
|---|---|
| `..Header`, `..Script` | five bytes for the calls `COP_SPAWN_..` and the actor lists, and the code behind them, which runs first |
| `.._Wait` | until `COP_WAIT_ON_SCREEN` and `COP_IF_PLAYER_WITHIN` hold |
| `.._Act`, `.._NextAttack` | the loop: where is the player, then an attack or a step. Bosses choose by `randomState` |
| `.._Hit`, `.._Death` | `onHitScript`, `deathScript` in the hooks of the actor. An ordinary enemy has none: the fight code throws it back and deletes it with coins (`Death_EnemyScript`), and most of the `deathScript`s end there too |
| `.._Message`, `.._Text` | helper that shows a text, only when `textBank` is 0, and is deleted. So a text is skipped when another one is on the screen; those that wait instead say so |
| `.._MissileDown/Up/Left/Right` | the missile: one round or until it is off the screen (`AF_OFF_SCREEN`), then deleted. Left and right are one script, mirrored |
| `..Player..`, `.._Held`, `.._Thrown` | script for the **player's** controller, given with `COP_START_PLAYER_SCRIPT` or `COP_SET_PLAYER_SCRIPT`; each ends with `Player_Stand` |

- **In line.** `COP_SWITCH_PLAYER_X` / `_Y` with a tolerance, mostly 10 to 24 pixels: three branches, before, in line, behind. A tolerance of 0 only asks for the side. `COP_SWITCH_PLAYER_FACING` asks where the *player* looks, not the enemy. `COP_SWITCH_PLAYER_AXIS` tells which way is longer.
- **Busy player.** Before an enemy takes hold of the player it calls `COP_IF_PLAYER_BUSY` with $BC00 and $FFFF: any bit in `playerState`, or one of these in `playerRequest`. While it holds the player, bit 15 of `playerRequest` is set.
- **Cannot die.** `hp` = $6100 or $6200 and a `deathScript` that is the `onHitScript`: hits are counted by the script. `COP_SET_STATS` with bit 7 changes the numbers of the monster and leaves the life.
- **Attack number.** `attackKind` picks the `attack` line of the monster; 0 is the touch.
- **Parts.** `COP_SPAWN_FAMILY..` makes parts that die with the root. A chain (Gossie, Parasite) puts each link half way between its neighbours in the actor list; a tail (last boss, Storm Master) takes the place that the part in front had some frames before, kept in work fields.
- **Hidden manager.** The ghosts, the Watcher, Hitoderon: the actor of the list is not seen, creates the parts, and waits for `spawnParam`, which they change.
- **Shared cells.** $04A4-$04AD belong to the enemy or boss of the map; `db/modules/enemy/ram.txt` has one name for each use.
- **End of a boss.** `actorsFrozen` + 1, effect $2A (both forms of Dark Gaia: song 1), explosions (`Boss_Explosion32`, `_ExplosionHigh`, `_Explosion64`), then `Boss_ReportDeath`: `bossesDead` + 1 after 60 frames. The script of the map waits for that or for `monstersLeft` = 0 and shows the text after the fight.

## Bosses

**Parasite** (map 140). The room gets dark and a round window of gas grows. Without flag $1B6 (the Ra Dewdrop) the player falls asleep and is taken to map 132. Else stage 1: ten hits on heads that look out of six holes, while a mouth on a chain snaps at the player. Stage 2: the flower. It takes harm only while it is open, and sends one large seed or six that follow the player.

**Dark Twins** (map 14D). One bird flies across the screen and throws three feathers near the player, at once also when it is hit; one time in four it dives and makes a tornado, whose helper moves the player away from its x. At half of its life it calls the second bird, which drops eggs from above. The fight is gone when flag $15F is set.

**Storm Master** (maps 16F and 170). First form: a pair of scythes, or seven of ten flames on the side of the player; a hit makes it close up until the player is farther away than $30 pixels. Its death starts map 170: the giant in the background, whose head goes about at random and is the only part that can be hit. It breathes fire that runs along the ground, or strikes a wall, so that stones fall. The room gets red during the fight. The messages of the fight call it a pagan god; the text of map 170 gives the name.

**Dark Morph** (map 18B), three fights with a new start of the map between them (flags $129, $1A4). *Yeti*: a block of ice breaks into twelve pieces that lie about, then 16 gusts push the player; it ends by time. *Mage*: flies about; its missile harms it only when the player strikes it back, which changes the side and the level of the missile. *Bats*: swoops with after-images; a hit turns it into eight bats for 500 frames.

**Hitoderon** (map 24C). The player stands on Gossie. A starfish swims round and throws spray, two crawl on Gossie and torment the necks. When the first one is dead, the others come down into the water; one hunts from above and clings to the player. Then the fire of Gossie must burn it off (`starfishAttached`).

**Bloody Mary** (map 277). Map 276 before it is the Doll. She throws her sceptre at marked places, appears at five places one after the other, or hides while a magic triangle hunts the player for 60 short moves.

**Dark Gaia** (map 280). A giant on a pedestal, four attacks with the same chance: beams from the four stone faces; three crystals that stay on the floor for 300 frames as tiles of the map; an orb of light, which a hit splits and sends away; two waves of the blade. Only a hit *while it throws the orb* makes it roll up and fly round the player; then it speaks, eight sentences in all.

**Dark Gaia, last form** (map 281). Body and tail are actors, head and trunk are layer 2, moved to the actor's place. `gaiaPose` tells the four arms what to show. Missiles from one, two or four hands (plain, fire = attack 1, ice = attack 2), falling or along the ground; after an attack a red laser with a chance of 1/8, 1/4 or 1/2 by the attack; and the cone of light, which halves the life about every 50 frames unless the player guards upwards. Its missiles use the tiles of spell 5, so each attack ends the shield of that spell. Death: flags $FE, $FF off, $1B1 on, map 00A.

**Shadowkeeper** (map 123, `foes/shadowkeeper.s`; the room, whose rows light up while the player climbs, is `enemy/shadowkeeper_room.s`). Body, claws, legs and tail are actors that take their orders from one cell, `keeperOrder` (`KEEPER_..`).
First part: it breaks a burning lamp beside it, spits while the player is far away, stabs with both claws or swipes with the one that is left. When both claws are gone the tail comes over the head; only now the body can be hit, and the tail strikes by itself. The fight begins with flag $001 and only while $109 is clear.

**War machine** (map 231, `foes/war_machine.s`). A searchlight looks for the player, then the machine comes down. The trunk is layer 2; arms, shoulders and three feet are actors of three hidden managers. Only the feet can be hit. Lightning, missiles, whip or the long whip, by the distance of the player. With all feet dead it opens a ball with seven bombs; when those are destroyed `FLAG_WAR_MACHINE_DEAD` is set and flag $2C2 opens the map.

**Seen in runs.** `python tools/game/bosses.py --missing` plays each of these fights twice and prints which routines ran, and with `last gaia --seed 2`, `--seed 3` some more of the last two. Together:

| Fight | Routines that ran | Not seen |
|---|---:|---|
| Parasite | 36 of 36 | |
| Dark Twins | 21 of 22 | the death |
| Storm Master, first form | 34 of 36 | waiting for scythes under way |
| Storm Master, second form | 23 of 26 | |
| Dark Morph | 48 of 51 | missile struck back to the side |
| Hitoderon | 25 of 27 | the death of the two on Gossie |
| Bloody Mary | 9 of 9 | |
| Doll | 12 of 14 | the player reaching the Doll |
| Dark Gaia, first form | 51 of 54 | the orb split by a hit; one is a table |
| Dark Gaia, last form | 73 of 101 | most missiles of ice, some of fire; guarding against the cone |
| Shadowkeeper's room | 9 of 15 | the start of an ember; the other five are tables |

The other rows that are missing are named `..Unused..`, and none of the routines with that name ran in any of the 36 fights. What was not seen is read in the code only.

## Defects of the original

- Slime: `Enemy_Slime_Part` chooses the values of monster 95 or 51 by a test, and `COP_SET_STATS` at CE:C2E7 then overwrites the choice with 51 (seen in a run, map 23E). The test would not work either: it reads `spawnParam` of the parent, which is the helper that makes the parts and not the slime.
- Bat: `Enemy_Bat_Hunt` computes a random place near the player and never stores it; the first move goes to the last target.
- Sabredog: two helpers (CE:B446, CE:B4DD) use a random number without a mask, so they run nearly always the longest way.
- Shield knight: the ball flies one pixel farther to the left than to the right (`clc` in front of `sbc`).
- Crested bird: the feather for a player below has no attack number, the one for a player above has attack 1.
- Miserly ghost: `Enemy_MiserlyGhost_LastSpeech` (and `.._UnusedSpeech`) tests `textBank` the wrong way round: it waits for a text to begin instead of its end.
- Watch out when reading: branches that nothing reaches (`..Unused..`), the pictures of arms that no pose of the last boss uses, and the ends of both banks, which hold pieces of the same scripts from an earlier link.
- Shadowkeeper: the switch at D9:A79D says that it has eight entries and has seven; the eighth number would jump into the code behind the table.
- War machine: `Boss_WarMachine_Act` draws a random place that it never uses (D9:ADAA); the attack behind the long whip is always the missiles (D9:AE24); one blade of the whip is made twice (D9:B972).
- High Cadet: the one on the right has the pictures for casting downwards when it casts.
- `foes` has five pieces that nothing reaches: D9:8F4F, 90C0, ADAA, B29F, B6C3.

## Open points

- Who sets the flags 1 and 2, for which the scripts of the maps 1DB and 1E6 wait, and who starts D1:9368 (`dodging_knight`), belongs to the event scripts, which have no names yet.
- The velocity numbers of `COP_ANIM_VEL..` are written as numbers: they count from the path set of the map.
- The poses of the last boss ($01-$30) have no names; the local labels `pose01` ... in the four arm scripts say which picture belongs to each.
