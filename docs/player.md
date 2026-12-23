# The player, travel over the world, and the scripts of bank C7

What the player can do and which script does it, the vehicles of the world map, and the parts of the game that stand beside them in bank C7: saved games, the opening, line effects, the ending.
The records of the actors and the services (`COP`) that the scripts call are in [engine.md](engine.md) and [cop-services.md](cop-services.md), tiles and maps in [scene.md](scene.md).
Every routine and script has a header: `python tools/show.py <name>` prints it, and the numbers on this page (frames, velocities, animations) are taken from there unless a line says otherwise.

| Module | Range | Holds |
|---|---|---|
| `player` | C4:8000-DEA5, C7:9160-979F, C7:C740-C91D | control and body scripts, shadow, carried things, swimming, ailments, defeat, what the A button does |
| `travel` | C4:DEA5-C5:0000 | world map on foot and by ship, plane, bird |
| `save` | C7:8000-8FDE, C7:CA62-CD0E | list of the saved games, save point, name, first values of a new game |
| `common` | C7:8FDE-9160, 987C-98C4, C91D-CA62, F64E-C8:0000 | camera, moving colours and tiles, tower ends |
| `opening` | C7:979F-987C, C7:F358-F64E | sign of the makers, recorded demo |
| `effects` | C7:98C4-C0D6 | world views, waves, circle and beam windows, lines of the spells |
| `ending` | C7:CEB1-EBFD | the pictures behind the names |

`python tools/show.py --unnamed <module>` prints 0 for each of them.

## Two records

The player is two actors.

- `playerActor` ($0DEA) is the body: place, picture, boxes, collisions. Its scripts are called `PlayerPose_..`; they play animations and set a velocity.
- `controllerActor` ($0DEE) has no picture. Its scripts, `Player_..`, read the pad, count the frames and choose the next script. A control script starts with `COP_SET_PLAYER_SCRIPT`, which gives the body its pose. Bit 0 of
  the first parameter says which of the two gets the script.

There is no table of actions and no number of the action. **The state is the address of the control script**; a way from one action to the next is a `COP_IF_PAD_ALL` with the address of the other. Tables are used only where a number comes from outside:

| Table | Index | Leads to |
|---|---|---|
| `PlayerArrival_Table` C4:87FE | way of arrival, from the map change | standing (0-4), or walking in from doors and stairs (5-14) |
| `COP` $5F with four addresses | `playerFacing` | the script for down, up, left, right |

`playerFacing`: 0 down, 1 up, 2 left, 3 right. Nearly each action exists four times by it. Left is the right one with the picture and the x velocity mirrored.

`Player_InitControl` (C4:A12E) runs once in each map. It spawns the helpers: `PlayerWatch_Main`, the controller, `Carried_Main`, `Shadow_Main`, `DoorCover_Main` and others.
`PlayerWatch_Main` runs beside the control script: it mixes the pad while the player is confused, counts `doubleTapTimer`, and starts climbing whatever the control script does.

Who else gives the controller a script: `Player_UpdateTerrain` (tiles under the feet), `Player_BlockedDown` .. (walls), the fight code (`Player_HurtControl`, `Player_Defeat`), `COP` services of maps, and `Player_Use`.

## Actions and the ways between them

"Fight" = the map has fights and a weapon is worn. Read a row as: in this state, the first that holds.

| State | Script | Ways out |
|---|---|---|
| stand | `Player_StandDown` .. | R = guard (fight); SELECT; A = `Player_Use`; L the same; X = menu; B = jump; d-pad = walk; A = thrust (fight) |
| walk | `Player_WalkDown` .. | second tap within 11 frames or Y = run; A = thrust (fight) or use; B = jump; released = stand; wall = push (tile $05), strain (tile $15) |
| run | `Player_RunDown` .. | released = 8 frames on, then skid; opposite = skid; sideways = turn; B = run jump; A = lunge (fight); wall = crash |
| skid, crash | `Player_SkidDown`, `Player_CrashDown` .. | stand; in the skid the pad may walk or guard |
| jump | `Player_JumpDown` .., `Player_JumpLoop` | 25 frames, steered; A in frames 8 to 18 = jump attack; B with a direction at the end = again |
| run jump | `Player_RunJumpDown` .., `Player_RunJumpLoop` | 24 frames, not steered; A in frames 8 to 20 = spin; lands running |
| guard | `Player_GuardDown` .. | while R is held |
| climb a ladder | `Player_ClimbLadder` | tile $1A; up, down; sideways steps off; B lets go; the ends lead to walking |
| climb a cliff | `Player_ClimbCliff` | tile $1F and item $7D; four directions; B lets go |
| fall down a ledge | `Player_LetGoDown`, `Player_LetGoUp` | until the ground: `Player_LandDown` .. |
| edge of a hole | `Player_BalanceOnEdge`, `Player_TeeterDown` .. | along the edge, back, jump, or into the hole |
| fall into a hole | `Player_FallIntoHole` | an exit of the map, or damage and `Player_ReturnToSafe` |
| swim | `Player_StepIntoWater`, `Player_Swim` | tile $13; without item $7C back to the safe place; the shore = `Player_ClimbFromWater` |
| crawl | `Player_CrawlStart` .. | A before cells of tile $1B; the end of the passage = stand |
| lift, carry | `Player_OpenOrLift`, `Player_CarryStandDown` .. | walking, running and both jumps have a carrying form; A throws, also in the air; no menu, attack or guard |
| hurt | `Player_HurtControl` | 26 frames, then stand |
| defeated | `Player_Defeat` | the return place, with full hit points |

`Player_Stand` (C4:87C1) is the common way back: it goes to the standing script of the present direction, and that one clears what the last action left in `playerState`.

## Attacks

The body script writes the kind of the attack to `ActorHooks::attackKind`, and the control script takes `AF_NO_ATTACK` away for the time in which the weapon hits. What a kind is worth is a matter of the fight code. The scripts here do not
ask which weapon is worn: weapons differ in their picture and in the fight tables only.

| Attack | How | Kind | Frames |
|---|---|---:|---|
| thrust | A, standing or walking | 0 | 16; a second A in time repeats it |
| rapid thrusts | A twice or more with 12 to 8 frames of the thrust left | 1 | rounds of 24, as long as A is pressed twice in each |
| jump attack | jump, A | 2 | until the ground, 3 frames of landing |
| lunge | run, A | 3 | 18 with the weapon on, 5 without |
| spin | run, B, A | 4 | until the ground, then a slide; A in the last 8 frames adds a lunge |

`playerAttackTypes` ($066E) gets one bit for each kind as well ($8400, $4400, $2400, $1400). It lies in the record of the player's attack, and `Damage_ApplyElements` tests it against what a monster resists or fears (docs/battle.md).

With the bit `AIL_SHIELD`, which spell 5 sets, the thrust also throws a shield (`Player_TryThrowShield`).

## When a hit does not count

- `stunTimer` of the body: not 0 = no hit. Below 0 it counts up and the picture blinks, above 0 it counts down. A hit sets -48 in water, in a passage and on a wall; the return after a fall -60; the hurt pose -1 until it ends.
- `AF_NO_HIT`: set by some scripts for their whole length.
- The lunge: 38 frames. The spin: 30 frames from the landing on. Climbing out of water: 25.
- The guard is no time without hits: `AF_PARRIES` makes the fight code test the parry box first.
- `PS_LOCKED` in `playerState` stops the terrain and climbing tests, so an action that must not be broken sets it.

## Ailments

`playerAilments` ($066C) has a bit for each, `AIL_..` in `db/modules/battle/consts.txt`; `ailmentTimers` a word for each, the first at $0672. `AIL_WEAK` halves the strength, `AIL_DEFENSELESS` the defence. The hit writes a positive time; `Ailments_Update` starts what belongs to it, makes the time negative and counts it to 0.
Four of them are poses that hold the player (frozen, immobile, asleep, toasted). They end when the player stands up again, since `Player_StandDown` clears the bits $01E0. In sleep each press of A takes 8 frames off.
The status display shows one picture at a time, that of the highest bit.

## Things in the hands

`Carried_Main` is one actor for all things. `liftedKind` is a record of five bytes that says what is in the hands, and `playerState` has `PS_HOLDS`. The body script of each step also gives the thing its script (`Carried_SetScript`),
so the thing always moves with the pose. Throws: standing or walking, running, in a jump, in a run jump.

A chest is a record in the table `Map_Chests` (D9:D859, [formats/mapdata.md](formats/mapdata.md)), one list for each map: x, y, flags, item word, own flag; $FF ends the list. Bit 7 of the flags adds a word with a flag that must be set, bit 6 a second item and a flag that chooses between them, so a
record has 7, 9 or 11 bytes. Bit 15 of the item word = money. Opened chests are flags from $8500 on (`chestFlag`).

## Travel over the world

Map 2 is the world on foot and by ship, map 5 the flights. Flags say what is under way: $0F0 to $0F4.

| Way | Scripts | Data |
|---|---|---|
| on foot | `WorldWalk_..`, `WorldWalkPose_..` | A on a tile $90-$9F asks for the plane (`World_RequestPlane`) |
| ship | `WorldShip_..`; by itself on a route: `WorldRoute_Begin`, `WorldRoute_Step` | ports `World_Ports`, 14 bytes each; routes `World_Routes`, legs of tiles and direction, $FFFF, then the map change |
| plane | `WorldPlane_..` | landing places `World_Landings`, 8 bytes each. `planeHeight` 0 to 2 with R and L, `planeSpeed` with Y and B |
| bird | `WorldBird_..` | flights `World_Flights`. It steers itself: 32 headings, `birdHeading`, one step at a time |

`World_FindPort` could send the ship to a map of its own for each port. In this ROM all sixteen records name map 0, so it never does.

In a flight the ground is a mode 7 picture with a size for each line. `floorStep`, `floorDistance`, `floorTop` and `floorAngle` are its four values; the ending uses the same ones.

## Bank C7 besides the player

- **Saved games.** `SaveSelect_Script` is the script of map 004, `SaveRecord_Main` the save point of the maps. Both use `menuRow`. `NameEntry_Main` enters the name; `NewGame_InitRam` writes the first values of a new game.
- **Camera.** `Camera_FollowPlayer` is an actor of every map with a player: it keeps the scroll values at `cameraActor`, so scripts move the camera by changing that cell.
- **Demo.** `DemoPlay_Main` plays a recorded pad on map 025; the persons there wait for landings of the player (`jumpsSeen`).
- **Ending.** `Ending_Script` loads one picture after the other, and `endingStep` tells the bird, train, airship and names what they may do. The bird is two records too, as the player.
- **Effects.** Most are tasks that write a table for each line of the screen and put it on the HDMA list in every frame. The spells (`SpellFx_..`) share `effectStep` with their script in bank CD.

## Seen in runs

Started from the states `fight`, `tower`, `village` and `control` of `inputs/story.inp`, with the actions of `tools/game/emu.py`; the log named the scripts of both records, and the pictures were looked at.

| Where | Pressed | Seen |
|---|---|---|
| `fight` | A; A four times; B, A; R; run and A; run, B, A | thrust, rapid thrusts, jump attack, guard, lunge, spin |
| `tower` | d-pad, double tap, B, let go | walk, run, jump, run jump, landing, skid |
| map 10E, at [272, 624] | UP, B, UP | ladder, let go, landing |
| map 152, at [400, 336] and [384, 160] | UP; DOWN | hole and way back; hit by a monster, ledge, hole, defeat |
| map 152, at [480, 448], item $7C | RIGHT, B, LEFT | into the water, swimming, stroke, out again |
| map 1B3, at [624, 640] | DOWN, A | crawling under a table |
| map 103, at [192, 608] | UP, A | a chest |
| map 051, at [96, 128] | A, RIGHT, B, A | lift, carry, carrying jump, throw in the air |
| map 169, at [912, 416], item $7D | UP, RIGHT, LEFT | climbing a cliff and over its edge: by the log only, the camera was elsewhere |
| map 169 | `playerAilments` = $2000, then $1000 | pictures of poison and confusion; confused, UP walks down |
| map 2 and map 5 | steering | world on foot, ship, route, plane, bird |
| maps 001, 004, 025, 026, 03C | | sign of the makers, list of games, demo, ending up to step $D, tower end; also the save point and the name |

Not seen: rapid thrusts and lunge in all four directions, teetering, pushing, the poses of the held ailments, the spell effects, the later steps of the ending. Their names rest on the code alone.

## Defects of the original

- PS bit $0200 (`PS_CARRYING_2`) is tested in many places and set nowhere, so the scripts `Player_CarryPressDown`, `..Up`, `..Right` and `..Left` never run.
- `AilmentIcon_Limits`: the word for the curse does not fit into the row. While its picture is shown, confusion or a poison that comes alone does not change the picture.
- `Player_CarryLandRunUp`: with UP still held it runs down for one frame.
- `Player_TestLadderAbove` takes x from the controller, not from the body.
- `Shadow_FindGround` compares a byte of a table with 16 bits, so the next entry counts too.
- On the way down a passage the test of the next cell is jumped over; on the way up it is made.
- Tests that never hold or change nothing: `playerFacing` = 8 in `PlayerWatch_Main`, a mask of 0 in `Player_ConfusePad`, `playerMoveModes` in `Player_RunJumpAttack`, equal ways in `Player_DropAtWall`.
- `SpellFx_StretchBg1` copies 256 bytes of a curve of 128; the rest is the code behind it.
- Left over from development: `PlayerDebug_Pad2` (second pad: full hit points, walk through walls), an older run jump over walls (`PlayerUnused_RunJumpDown` ..), older scripts of carried things.

## Open

- What a kind of attack is worth stands in [battle.md](battle.md) (`Damage_ApplyElements`); the boxes of the weapons are not described.
- 87:8FDE and 85:EF9C are spawned with the player; the first is `Camera_FollowPlayer`, the second belongs to the fight module.
- The actor header of the demo begins one byte before its file, at C7:F357.
