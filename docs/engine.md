# The engine (C0:8000-C0:FFFF)

How the core of the game works: records, one frame, the passes, drawing, walls, the actor lists of the maps. The services that scripts call are in
[cop-services.md](cop-services.md). Names are those of `db/modules/system` and `db/global`; every routine has a header that `python tools/show.py <name>` prints.

The code runs in the fast mirror (banks $80-$BF), with D = 0 and DB = $81. "Bank 84" and "bank 85" below mean code at 84:xxxx (C4:xxxx in the database).

## Records

### One actor, four places

An actor is one thing of the world with a script: the player, a person, a monster, an effect, an invisible helper. There are 63. X holds the address of the record,
$1000 + n * $40, and the same X reaches four areas of $40 bytes:

| Operand | Symbol, struct | Real address of record n | Holds |
|---|---|---|---|
| `a:$00xx,x` | `Actor` | 7E:1000 + n * $40 | place, flags, script, animation, list links |
| `f:$7F00xx,x` | `actorMotion`, `ActorMotion` | 7F:1000 + n * $40 | loops, velocity lists, step of this frame, body box, talk script |
| `f:$7F10xx,x` | `actorHooks`, `ActorHooks` | 7F:2000 + n * $40 | scripts that events start, fight values |
| `f:$7F20xx,x` | `actorWork`, `ActorWork` | 7F:3000 + n * $40 | working space of the services, events |

So the "parallel arrays" at 7F:0000, 7F:1000 and 7F:2000 are extensions of one record of $100 bytes whose first quarter lies in bank $7E because it is used most. The fields are in
`db/global/structs.txt`. `ActorWork` $00-$14 is shared by several services (views `move`, `arc`, `orbit`, `chase`, `camera`, `helper`): only one of them can work at a time.

- **Free records** stand on a stack (`freeActorStack`, `freeActorTop`). When it is empty, the allocation returns carry set and `dummyActor` ($1FC0), so that a caller that does not test the carry writes
  into memory that nobody reads.
- **List.** Living actors form a list (`firstActor`, `prev`, `next`, `lastActor`). Its order is the order in which scripts run. New actors are put next to their creator.
- **Copies.** A new actor starts with the script, place, graphics and velocity table of its creator (`Actor_InitCopy`), hidden; then the service sets what is different.
- **Parent and family.** `parent` is the creator. `Actor_DeleteChildren` finds only the children that follow their parent directly in the list. `familyRoot` is separate, for the family services.

### Tasks

A task is a small script without a place: palette and tile animation, waves, timers. 16 records of $10 bytes at 7E:0E00 (`Task`), with the two extensions `taskMotion` (7F:0000,x) and `taskWork`
(7F:0100,x). `taskBitmap` holds which are used. The field `script` is at $0A in both kinds of record, `loopStart`..`returnBank` at the same offsets of the extension: therefore the loop and call services
work in tasks too. `wait` is at $0E in both as well.

### Events

Other parts of the engine never change the script of an actor themselves; they set a bit in `ActorWork::events`. The next actor pass calls `Actor_RunEvent`, which takes the highest bit, clears all, and
puts the hook that belongs to it into `script`. With `EV_LOCKED` nothing happens. The handlers are the routines `Event_On..` of the table `Actor_EventHandlers`:

| Bit | Event | What starts |
|---|---|---|
| `EV_DEATH` | no hit points left | `deathScript`, or `Death_EnemyScript` |
| `EV_BREAK` | broken | `breakScript` |
| `EV_HURT` | hit and thrown back | `Hurt_EnemyScript` (`Hurt_PlayerSideScript` for the player's side); the script is kept in `savedScript` |
| `EV_HIT` | hit that it survives, with or without harm | `onHitScript`; $FFFF = `Actor_TalkBreak` |
| `EV_PARRIED` | own attack was parried | `onParried` |
| `EV_HIT_TARGET` | own attack met | `onHitTarget` |
| `EV_LEDGE`, `EV_SLOPE`, `EV_TILE_CD` | walked against such a tile | `onLedge`, `onSlope`, `onTileCd` |
| `EV_MISSILE_WALL` | a missile met a wall | `onWallLeft`, or it bursts (`Missile_BurstScript`) |
| `EV_WALL_LEFT` .. `EV_WALL_DOWN` | way closed | `onWallLeft` .. `onWallDown`, each used once |

## One frame

`Main_Loop` runs once a frame. The part in the middle depends on `frameMode`, through the address in `mainFrame`:

1. `C6:8000` waits for the vertical blank and reads the pads; `Main_CheckPause`; the HDMA list is emptied.
2. Early tasks (`Task_RunEarlyForMode`).
3. Map change when `nextMap` is not 0 (`CD:86F8`), exits of the map (`CD:8797`).
4. Then, with the NMI off:

| | `Main_FrameNormal` | `Main_FrameSpell` | `Main_FrameMenu` |
|---|---|---|---|
| actors | `Actor_RunAll` | `Actor_RunSpellFrame` | `Actor_RunMenuFrame` |
| drawing order | `Draw_Collect` | `Draw_CollectSpellFrame` | `Draw_CollectMenuFrame` |
| fights | C5:D319, C5:D3A4 | C5:D42B | - |
| scrolling | `Scroll_UpdateLayers` | `Scroll_UpdateSpellFrame` | `Scroll_UpdateLayers` |
| late tasks | `Task_RunLate` | `Task_RunLate`, spell palettes | `Task_RunLateMenu` |
| sprites | `Oam_Build` | `Oam_Build` | `Oam_Build` |
| status display | C5:E9D6 | C5:E9D6 | - |

5. `Main_ChooseFrame`, NMI on. The NMI (C5:FA27) copies the sprite list, the palettes and the queued transfers.

A script that has to wait in the middle of its code (map change, text, menus) runs whole frames itself: `Frame_RunNested` with the actors that have `AF_RUN_NESTED`, or `Frame_RunNestedMenu` with those that have
`AF_RUN_IN_MENU`. While a song is uploaded to the sound processor, which keeps the main program busy for many frames, the NMI runs `Frame_RunWhileLoading`; actors with
`AF2_NOT_WHILE_LOADING` rest there.

### The actor pass

For each record in the list: event, then script when `wait` is over, then velocity lists (`Velocity_Update`), then the move with the walls (`Actor_Move`), then `Player_UpdateTerrain`. The script is started with
an RTL to its address and a far return address on the stack: that is why `RTL` ends the script's frame. Hidden actors only run their script, unless they have `AF_MOVES_HIDDEN`; in spell frames they always move.

Speed comes from lists, not from a field: a list entry is a number of frames and a number of pixels per frame, so any pattern (1, 1, 0, ..) gives fractions of a pixel. The end mark is followed by the address where the list goes on.

## Drawing

- `Draw_Collect` notes the visible actors with the key (255 - screen y) * 2 and sorts them by key: lower on the screen = in front. `AF2_SORT_*` move an actor by a pixel or to an end.
- `Oam_Build` writes the overlay sprites, the map sprites, then the actors. The attribute word of each piece is exclusive-ored with `oamAttr`, which gives flips and palettes without a second frame set.
- The priority of a piece is that of the frame set, unless `oamAttr` has priority bits or `AF2_OWN_PRIORITY` is set. `Actor_Move` sets the bits when the actor stands on tiles with bit 0 in `TileRules`.
- Streamed actors (`AF2_STREAMED`: the player, two large monsters, and one more slot) have their tiles in ROM or in 7F:E000; for each new frame `Stream_Prepare` queues copies of the different tiles, at most 8 in a block.
- A frame set starts with one word for each animation; an animation is a list of steps of four bytes (time, facing, offset of the frame); a frame has the extents, three boxes (body, attack, hit) and pieces of seven bytes.

## Walls

The map is one word for each cell of 16 pixels at 7E:A000: bits 0-8 metatile, bits 9-13 tile type, bit 14 a mark of its own, bit 15 "an actor stands here" (`Cells_Occupy`).

`Actor_Move` moves in x, then in y, and tests the cells that the body box enters:

- **Ordinary actors** look the type up in `TileRules`: free (with a level) or closed; types that raise an event are chosen by `Collide_UpEvents` and its siblings.
- **The player's side** (`AF_PLAYER_SIDE`) tests two cells. Four tables for each direction (`Collide_UpFirst`, then `..AfterFree`, `..AfterSpecial`, `..AfterSolid` for the second cell) decide between free, closed, "nudge" (move
  one pixel sideways, so that the player slips round a corner) and sliding along the diagonal walls (types 6 `/` and 7 `\`).
- **A closed way of the player** calls `Player_BlockedUp` .. `Player_BlockedRight`, which start the pushing, climbing, jumping and bumping scripts.
- **Missiles** look at one cell (`Missile_TileHandlers`).

Tile types, as far as the engine tells them apart:

| Type | Meaning | Evidence |
|---|---|---|
| 0, 1 | floor of level 0 and level 1 | `TileRules`, `TileLevel_Table` |
| 2 | free, but closed for all but the player's side on maps with `MAPF_ACTION` | `TileRules`, `Actor_Move` |
| 3, 4 | wall | `TileRules` |
| 5 | wall that can be pushed against after 30 frames | `Player_BlockedUp` |
| 6, 7 | diagonal walls | `Collide_UpDiagonal6`, `Collide_UpDiagonal7` |
| 8-$B | ledges; 8 is one that the player drops down | `Player_TestLedge`, `Player_BlockedUp` |
| $C, $D | wall that raises `EV_TILE_CD` | `Collide_UpEvents` |
| $11 | floor of level 1 in front of which sprites keep priority 3 | `TileRules`, `Player_UpdateTerrain` |
| $12 | edge of a hole | `Tile_IsHoleOrEdge` |
| $13 | water, the player swims | `Player_TestWater` |
| $14 | hole | `Player_UpdateTerrain` |
| $15 | wall with a pose of its own | `Player_BlockedUp` |
| $16 | floor with sprite priority 3 | `TileRules` |
| $1A | the player climbs there | scripts of bank 84 |
| $1F | ledge that can be climbed with an item | `Player_TestLedge`, bank 84 |

The world map has no types: `World_TestCell` compares the metatile number (water $A0-$BF, landing places $88-$8F).

## Actors of a map

`Map_SpawnActors` reads the list of the map (tables at 82:8000 and 83:8000, one word for each map). An entry has a first byte that is either a kind or a part of `oamAttr`:

| First byte | Entry |
|---|---|
| $FF | end |
| $FE | helper without place: param b, script l |
| $FD | helper with place: x b, y b, param b, script l |
| $FC | the next entry goes behind the player in the list |
| $FB | task: param b, script l |
| $FA | script flags as in `COP_IF_FLAGS` and an address: jump in the list |
| $F0 | sizes and data of a mode 7 map |
| other | actor: x b, y b, param b, script l, graphics l; when param has both bits $C0 also break script l, cleared flag w, map change b |

Places are in cells. A script address points to a header (animation, `flags`, `flags2`; for a task only a word of flags) in front of the code. A graphics record names the frame set, wander style, velocity table, entry of the monster table, palette and
tiles; `Gfx_LoadRecord` unpacks them. An actor without a graphics address shares those of the one before.

## Other services

- **Random numbers:** 86:8236, 16 bytes of state (`randomState`). **Multiply and divide:** 86:81B0 and 86:81C7.
- **Script flags:** `scriptFlags`, bit n & 7 of byte n / 8; `Flag_Write`, `Flag_Test`. `clearedFlags` with the same numbering for monsters that do not return.
- **Pads:** 86:8000 with `padIgnore` (button counts as up until released), `padDisabled` and `padRepeat`.
- **PPU registers:** queue `ppuQueue`, written in the vertical blank. Queues for tiles and map cells at 7E:0920 and 7E:088E.
- **Palettes:** `paletteBuffer` goes to the CGRAM in every NMI; a fade is a script that calls `COP_FADE_TO_PALETTE` or `COP_CROSS_FADE`, one step at a time.

## Not understood

Every routine of the module has a name. Open are:

- C0:8297-C0:8378 (not reached by any traced code): writes numbers into 7F:D294 and waits for 7F:0CB4. It looks like a test display of the map number; no caller was found.
- C0:C746, C0:C8B9 and C0:C93F: three times the same 13 bytes, which clear `xStep` and `yStep`. No path leads there.
- Bit 14 of a map word: `Cells_ReadBox` returns it as bit 5 of the type; it comes from the attribute of the block, and in the data of the maps one single block has it.
- `Player_UpdateTerrain` loads `playerState` at C0:CCF6 and overwrites it in the next instruction.
- `Scroll_UpdateLayers` calls 8D:837A (new rows and columns) only once, behind the first layer.

## Defects of the original

Besides those in [cop-services.md](cop-services.md):

- `Player_TestDropIntoHole` does not use its fourth comparison: three corners over a hole are enough.
- `Cells_ReadBox` does not save the cell of the row it is in: a box of three rows reads the second row twice.
- `Actor_Move` ORs a coordinate into `oamAttr` for an `AF_PLAYER_SIDE` actor that is not the player, because the fine wall code uses the cell for the old place where the other code keeps the priority.
- `Collide_LeftDiagonal7Upper` looks at the cell above the wall where its mirror image looks below.
- `Map_SpawnActors` stops for ever when a map has a list in both tables.
