# Scene, screen and world map

The engine-side code outside bank C0: how a map is loaded and changed, how the picture gets to the PPU, how the layers scroll, and what the spells, the menus and the world map need of all that.
The core loop, actors and walls are in [engine.md](engine.md), the services of the scripts in [cop-services.md](cop-services.md), the packed data in [formats/packing.md](formats/packing.md) and
[formats/maps.md](formats/maps.md). Every routine has a header; `python tools/show.py <name>` prints it.

| Module | Files | Holds |
|---|---|---|
| `scene` | pools, unpack, loader, startup, chase_orbit, arc, map_change, map_cells, items, places, map_state, follow | loader and unpacker, change of the map, map words, first values of RAM and registers, pools of actors and tasks, money and inventory, and the moving parts of four COP services |
| `screen` | nmi, frame, transfer, dma, sine_tables, scroll, animation, spell_screens, menu_switch, palette_fades, polygon | vertical blank, pads, PPU queue, scrolling, HDMA list, animations of colours and tiles, screens of the spells, change to a menu and back, window polygons |
| `world` | map_rows | rows and columns of the world map |

The code runs in the fast mirror (banks $80-$BF) with D = 0 and DB = $81. "Kind" below is `mapChangeKind`.

## The vertical blank

`Nmi_Main` (C5:FA27) runs in every frame in which the NMI is on (`Nmi_Enable`, `Nmi_Disable`). Its order is its contract, because the blank ends at line 311 (PAL):

1. HDMA off; scroll registers (`Scroll_WriteRegisters`); 512 bytes of `paletteBuffer`; `fixedColors`; 544 bytes of sprites; the mode 7 matrix `mode7A`..`mode7D`, `mode7CenterX`, `mode7CenterY`.
2. New columns and rows of the map (`Nmi_CopyMapEdges`), tiles of streamed sprites (`Nmi_CopySpriteTiles`), the screen of a spell (`Nmi_SwitchSpellScreen`), `vramQueue` (`Nmi_FlushVramQueue`).
3. Only while the beam is still in lines 225-255: `tileQueue` (`Nmi_WriteTileQueue`), one double row of the window (`Nmi_CopyWindowRow`), the copies of the text engine. What finds no time stays for the next frame.
4. The HDMA channels of `hdmaSlots`, sound ports or the frames of a song upload, frame counters.

The queues:

| Queue | Record | Filled by | Limit |
|---|---|---|---|
| `vramQueue` 7E:0920 | `VramTransfer`, 10 bytes | tile animations, spells, `VramQueue_Add` | `TileAnim_QueueTiles`: four entries, and $280 bytes a frame, above which it stops the game |
| `tileQueue` 7E:088E | `TileWrite`, 4 bytes | `Map_PutBlock1`, `Map_PutBlock2` | none |
| `ppuQueue` | register, value | `COP` services | written by `PpuQueue_Flush` at the start of the frame; the last entry first |
| `hdmaSlots` 7E:008C | `HdmaSlot`, 5 bytes | `Hdma_Add..` in each frame | seven, not tested |

`Hdma_ClearList` empties the HDMA list at the start of each frame, so an effect has to put its table on it every time. The mode follows from the register (`Hdma_ModeOfRegister`), or is given (`..Mode`).

`Frame_WaitVblank` (C6:8000) is the other half of a frame: it waits for the blank, flushes `ppuQueue`, reads the pads through the button choice of the options, `padIgnore`, `padRepeat` and `padDisabled`, and counts the
play time. `Pad_ReadOrPlay` can record the pad or play a recording (`padRecordMode` 1, 2); no traced code sets the mode.

## Loading a map

`Map_Build` (CD:8AED) makes a map in forced blank: it clears the cells of the last one, runs `Scene_Load`, empties the pools of actors and tasks, spawns the actors, applies what flags change
(`Map_ApplyFlagChanges`, `Map_ApplyChests`), runs actors, tasks, actors, and fills both layers (`Scroll_FillLayer`).

`Scene_Load` (C6:86ED) reads the header of the map (`Scene_ReadHeader`: upper half of `mapFlags`, settings byte) and then its load script. `Scene_ScriptOfMap` has the script of each map, `Scene_ScriptByNumber` those that
several maps share. The commands are in [formats/maps.md](formats/maps.md); the first set bit from the top picks the routine (`Load_Tiles`, `Load_Palette`, `Load_Blocks`, `Load_Tilemap`, `Load_Control`, `Load_Picture`,
`Load_Sound`, `Load_Sprites`). Control commands:

| Second byte | Routine | |
|---|---|---|
| $00 | `Screen_ApplySettings` | the third byte is a settings byte, as in the header |
| $FF | `Script_Goto` | goes on in another script |
| $FD | `Script_If` | the same when a flag is not set; with bit 15 when it is set |
| $FC | `Script_Song` | looks the song up in the script of map 0, which is the list of all songs |
| $FA | `nextScript` | script that runs when this one has ended |
| $F9, $F8 | `Script_Call`, `Script_Return` | call and return; a number with bit 15 makes a call that ends at the next label or goto |
| other | | label |

**Cache.** The loader keeps the ROM address of everything it has loaded: `tileSlots` for each $800 words of VRAM, `loadedBlocks1`, `loadedTilemap1`, `loadedFrames` and so on. `Cache_Test` compares and
replaces; a command whose asset is there does nothing. Maps of one region share their data and change fast for that reason. Who overwrites one of these places has to clear its cell.

**Unpacking.** `Unpack_ToRam` writes to `unpackTo` in bank $7E or $7F. `Unpack_ToVram` works through a ring of $2000 bytes (`unpackRing`) and sends it by DMA each time it is full; only whole pages are sent.
`Unpack_ToRamOrBuffer` with target 0 fills the ring and stops.

**Map in RAM.**

| Address | Name | |
|---|---|---|
| 7E:2000, 7E:3000 | `blockTable1`, `blockTable2` | 512 blocks of four tile words; with `BLOCKS_SHARED` the second is a copy |
| 7E:A000, 7E:E000 | `mapWords1`, `mapWords2` | one word for each block: number (bits 0-8), attribute (bits 9-15) |
| 7E:C000 | `storedMap` | a third tilemap, from which scripts copy pieces |
| 7F:0000, 7F:0200 | `blockAttributes1`, `blockAttributes2` | one byte for each block |
| 7E:7000, 7F:4000 | | frame set, path sets |

A map in layer 1 of more than 16 screens covers the stored map; in layer 2 more than 16 screens stop the game (`Map_SetSize`). `Map_SetMeasures` works out the masks with which all others count
(`mapMaskX`, `mapMaskY`, `mapOffsetMask`, `mapRowBytes`, `mapRowMask`). Sizes that are not a power of two get the next larger mask; a map joins at its sides only when its width is one.

`Map_CellOffset` gives the offset of the word at a point, `Map_NextRight`, `Map_NextLeft`, `Map_NextUp`, `Map_NextDown` the neighbours with the wrap at the edge (carry set). `Map_PutBlock1` changes a word and the screen, `Map_SetBlock`
only the word.

## Changing the map

`Map_CheckExits` (once a frame) compares the player's block and pixel place with the list of the map in `Map_Exits` (C1:8000, `MapExit`). With bit 15 in `map` the exit has a list of `MapGoal` records, and flags choose
(`Map_ChooseExit`). `Map_TakeExit` sets `nextMap`, the arrival and the kind, and lets the player walk out by one of the scripts `Map_LeaveScripts` for `mapLeaveDelay` frames. `Map_ChangeIfWanted` sees `nextMap`,
makes the screen dark, calls `Map_Build` and lights it again. A script can do both fades itself (`mapLoading`).

| Kind | Out | In |
|---|---|---|
| 0 | plain, a frame for each step | plain |
| 1 | slow, five frames | slow |
| 2 | black at once | plain |
| 3 | black at once | at once |
| 4 | mosaic | mosaic |
| 5 | mosaic | at once |
| 6 | to white, then dark | slow |
| 7 | to white, then dark | light, then back from white |

During a fade whole frames run in `Frame_RunNested`. The two fades over white work on `paletteBuffer` with the copy `savedPalette`, and leave out the colours of the text layer (1-3, 5-7, 11).

`Map_StoreReturnPlace` keeps the place in front of the exit on `MAPF_4000` maps; `Map_MarkVisited` sets a bit in `placesVisited`.

## Scrolling

Each layer has a target (`cameraX`..), a scroll position (`scrollX`..) and a map in VRAM of 32 by 32 or more tiles. `Scroll_FollowCamera` moves the position towards the target by at most 8 pixels in a frame, and when a tile edge is crossed it
builds one column or row of 32 map words for the NMI (`Scroll_BuildColumn`, `Scroll_BuildRow`). The cells of a layer lie at the same distance: layer X = 0 or 2 is an index into words, and the builders set D = $0800 + X.

`Scroll_MoveSecondLayer` sets the target of layer 2 by the settings of the map: a ratio of layer 1, `LAYER_DRIFT` (its own speed besides that of layer 1), or `LAYER_LIST` (steps from a list, set by a script).
`Camera_SetLimits` takes the limits from D9:C57A.

## Palette and tile animations

Tasks started by `COP_PAL_ANIM` and `COP_TILE_ANIM` call these. `PalAnim_NextStep` and `TileAnim_NextStep` read the next entry (`PalStep`, `TileStep`) of a list into the task; `PalAnim_CopyColors` and
`TileAnim_QueueTiles` carry it out as often as `rounds` says. A palette step of three bytes goes to `fixedColors`. The tile tables lie in two banks; bit 15 of a word in bank $9D picks the second
(`TileAnim_FindBank`).

## Screens of the spells

A spell with a picture of its own takes the two layers of the map away for its duration: maps at VRAM $6000 and $6400, tiles at $3000, sprite tiles at $4B00. Six tables with one entry for each of the 15 spells say what is loaded
(`Spell_BgTiles`, `Spell_Map1`, `Spell_Map2`, `Spell_SpriteTiles`, `Spell_BgColors`, `Spell_SpriteColors`). The spell script calls in this order:

1. `Spell_BlackColors`, `Spell_BeginScreen`; then `Spell_QueueBgTiles`, `Spell_QueueMaps`, `Spell_QueueSpriteTiles`, each $200 bytes a call and counted by `spellLoadStep`.
2. `Spell_ShowScreen`: `screenSwitch` = the number of the record in `SpellScreens`; the attack values of the spell go to 7E:0666-066B. `spellFade` counts from 30 down for the fade-in (`Spell_LoadPalettes`, `Spell_DarkenColors`).
3. While it runs, `Spell_ScrollLayer` moves the two layers, with map rows from ROM (`Spell_BuildRow`).
4. `Spell_EndEffects`, then `Spell_EndScreen`: `screenSwitch` = -1, and the NMI restores the registers of the map from the `screen*` copies. `Palette_Restore`, `Spell_StartReactions`.

`Spell_BeginWithoutScreen` is the start for spells that are sprites over the map. With `FM_SPELL_SCROLL` the parts for the screen are left out. `Spell_StartReactions` starts what an actor has set with `COP_SET_SPELL_REACTION`.

## Window polygons

`COP_LOAD_CIRCLE` and its siblings do not draw a circle: `Polygon_Load` takes one of nine shapes with 3 to 8 corners, `Polygon_TurnCorners` turns it by `polygonAngle` (256 steps), and `Polygon_TraceSides` writes its left and right edge for each
line. Registers $2126 and $2127 get them by HDMA; two sets of tables are used by turns. The "growth" of the services is the number of steps it turns in a frame.

## Menus

`Menu_FadeOut`, `Menu_SaveScene`, `Menu_RestoreScene`, `Menu_FadeIn` surround every full-screen menu. Saved are the sprite tiles at VRAM $5000, colours, scroll and size cells, what blocks and stored map were loaded, and the player's place, all in
7E:4500-4557, 7F:0400, 7F:0803 and 7F:B000. The tiles of the map are not saved: they are unpacked again by `tileSlots`.

## World map

The world map is a mode 7 layer of 128 by 128 tiles (`SCROLL_WORLD`, layout 2 of the settings byte). Its cells are bytes, not words, and too many for RAM: 7E:A000 is a ring of 64 rows around the picture, filled from ROM.
`World_LoadRow` copies a row from the bank `worldBank` or from $9B and then lays the changed pieces over it (`World_ApplyPieces`, list at DA:0000). `World_BuildColumn` and `World_BuildRow` make 128 tiles from `worldBlocks`
for the NMI (`Nmi_CopyWorldEdges`), $180 pixels outside the scroll position. `World_CellOffset` is the counterpart of `Map_CellOffset`.

`Mode7_SetMatrix` sets the matrix from an angle and two factors ($0200 = full size). `Mode7Floor_Script` is a task that draws a tilted plane: a matrix for each line in three HDMA tables, for four channels.

## Parts of COP services

- **Chase** (`COP_CHASE_*`, C7:C0D6): aims at an actor, turns by at most one of 16 directions, moves along one of 17 slopes. `Chase_Steps` spreads the pixels of a slope over 16 steps.
- **Orbit** (`Orbit_SetX`, `Orbit_SetY`): place on a circle, 512 steps, radius up to 511.
- **Arc** (`Arc_Init`, `Arc_Step`): a flight between two points, half the distance times a cosine, the same for x and y: a straight way with a soft start and end.
- **Follow** (`Follow_Step`): keeps an actor 16 pixels behind another one on its trail.

## Money and items

`Money_Add` (up to 99999, BCD), `Money_Pay`. `inventory` has pairs of item and number; `Item_FindRange` gives each kind its places, nine of each at most.

## Not used by the game

No traced path leads to these: `Actor_Free`, `Map_IsOnExit`, the four `Map_Next..Old`, `Map_SetBlockAtActor`, `Counter_Add`, `Actor_StepFarVelLists`, `Arc_InitIfGoal`, `Mode7_SetMatrixByZoom`. They are named by what
their code does. C5:FE12-FE41 (`SpellScreens_OldTail`) is the rest of an older table.

## Not understood

Every routine has a name. Open are:

- `SongChangeB_Script` (CD:94C5-950A) stands as data. It is the actor script behind `COP_PLAY_SONG_B`, runs on into `SongChange_Init` and belongs to the sound module.
- 7E:04A2, 7E:04F6, 7E:04FA, 7E:0972 and 7E:0046-004D are only cleared here; their users are in the player and actor scripts.
- `screenFlagBits`, `polygonLastAngle`, `polygonLeft` are written and never read.
- In `LAYER_LIST` the bank of the list is what $3C holds at that moment; which script sets it was not looked for.

## Defects of the original

- `Chase_SlopeOfY` and `Chase_SlopeOfX` read the remainder of their division instead of the quotient, so the slope is right only by chance. `Chase_Turn` and `Chase_TurnBack` divide the slopes among the directions the other way round than
  `Chase_Directions`. A turn by one direction leaves the old animation.
- `Load_Tiles` has `and $2000` where `and #$2000` is meant, twice; the open bus happens to give a value with that bit.
- `Load_Picture` has `and #$00`, so the picture with an address of its own always goes to address 0; and when its first byte is 0, the second is read as a command.
- `Text_ClearLayer` reads VMAIN where it should set it.
- `Spell_ScrollLayer` keeps the timer for y only when a tile edge is crossed: the layer moves every frame until then.
- `Counter_Add` compares a BCD number with 1000 in binary.
- The entry for $210B in `PpuQueue_Copies` cannot be reached.
- `Task_Allocate` never gives out record 0.
- `Map_SetSize` (layer 2 too large) and `TileAnim_QueueTiles` (too many bytes) stop in an endless loop.

## Neighbouring areas in `unsorted`

| Range | Purpose |
|---|---|
| C5:A188-D190 | menus and shops |
| C5:D190-E7AE | fights: hits, damage, its numbers, experience |
| C5:E7AE-F8CD | status display; C5:E7AE and C5:E9D6 are called by the main loop and by the map change |
| C5:F8CD-FA27 | helpers of the fights |
| C6:AA9C-B8D6 | song upload (module `sound`) |
| C6:BB4A-E7EE, C6:E932-C7:0000 | title, intro and scene scripts |
| C7:8005-BFxx | save point, record, menu and ship scripts; C7:9118 keeps the player's place |
| C7:CC64 | reset for a new game (calls `Memory_ResetFirstValues`) |
| CD:A07F-A3EE | overview plan of the dungeons |
| CD:A6FB-A889 | save RAM: slots of $500 bytes from $30:6100, checksum |
| CD:B841-B90A | script that depends on the map |
| CD:B90A, CD:BC9B, CD:BCC3 | tables: change of the map, attack values of the spells (four bytes each), monsters |
| CD:DAxx-F7xx | scripts of the spells |
