# The COP services of the engine

Scripts of actors and tasks are 65816 code that calls the engine with `COP #n`. `Cop_Dispatch` (80:8378) jumps through `Cop_Handlers`
(80:83B2, 240 words, $EF is the last). The parameters stand behind the two bytes of the `COP`; the handler skips them. The records and their field names are in
`db/global/structs.txt`, the design in [engine.md](engine.md).

`db/services.txt` declares names and parameters. The source writes each call as one line, `COP_IF_FLAG SET | FLAG_ELDER_MET, @afterTalk`; the constants for the parameters are in
`db/modules/system/consts.txt`. The first four columns of the table below come from the declarations: `python tools/game/cops.py doc` writes them, `make check` compares them.
`python tools/show.py COP_WAIT` lists the calls of a service, `show.py FLAG_X` or `show.py 'StoryFlag=$012'` those with a flag.

## Rules

- **Calling.** 16-bit A and index, D = 0, X = record of the script (actor or task). A handler takes the record from the X of the caller.
- **After a service that goes on:** X = record, P as before. A holds nothing useful unless the table says so. Y = record, except after services that create something
  (Y = new record; $1FC0, the dummy record, when none is free) and where the text says otherwise.
- **How a script runs.** Once a frame the pass over the actors calls `script` with a far return address on the stack, when `wait` has run out. `RTL` ends the frame
  without changing `script`, so the same code runs again in the next one. `COP_LABEL`, `COP_YIELD`, `COP_WAIT`, `COP_GOTO..` and all services that wait set `script`.
- **Ending the frame.** A service marked "yes" or "repeats" takes the four bytes of the `COP` from the stack and returns with `RTL`. That is only right at the top level of
  the script. Inside a `JSR` or `JSL` the return address of the subroutine would be used.
- **"Repeats"** means: the service makes its own `COP` the resume address, ends the frame, and tries again. When its condition is met, it goes on in the same frame.
- **Resume address.** The animation services ($80-$8D, $39, $3A) also make the address behind their parameters the resume address. `COP_ANIM_WAIT` relies on it: it ends the frame
  without setting `script`, so it needs a resume address on itself (`COP_ANIM`, `COP_ANIM_WAIT` in a row have it).
- **Far or near.** `l` is a far address (low word, bank). `w` addresses of scripts, text and tables lie in the bank of the script.
- **Branch targets** are near; the script goes on there in the same frame.
- **Flags.** A script flag number has 12 bits (0-$FFF). Bit 15 of the parameter is the wanted state for $05 (reversed: 0 waits for "set"), $07, $08 and $48.
- **Decimal numbers.** Money, variables and shown numbers are BCD.
- **Animation.** `anim` counts in the actor's frame set. The step time goes to `wait`, so the script sleeps for the length of each step (not with $E4, $E5).
- **Directions.** 0 down, 1 up, 2 left, 3 right. Pictures look to the right; left is the horizontal flip.
- **Tasks.** Services marked (task) use fields of a task record; they must not be used by an actor.

## Defects of the original

- $12 `COP_IF_ACTOR_NEAR` compares the other actor with a rectangle around itself instead of around the caller.
- $A9 `COP_TASK_FIRST` does not skip its parameters when no task is free: the three bytes run as code.
- $C2-$C5 on the world map: when the tile in front of the actor is a landing tile, the handler reads a word six bytes behind the first parameter as an address, as for $C7-$CA, although
  these services have one word only (`World_TestUp` and its three siblings).
- $28 with bits 2-3 = 3 makes `Wander_StartWalk` read behind its table.
- $DB writes 2 into `facing` when an actor that looks to the right stops in front of the player.

## Services

Parameters: `b` byte, `w` word, `l` three bytes; `[...]` only in some cases; `..` a list; ` / ` between two forms that differ more. Bytes: `end` = the script does not go on behind the parameters. "Ends the frame": *no*; *yes*; *repeats* until its condition is met; *never continues* = a jump or a deletion.

| No. | Constant | Parameters | Bytes | Ends the frame | What it does |
|---|---|---|---|---|---|
| $00 | `COP_CALL_SCRIPT` | l script | 3 | no | Calls a script part: stores the return address in returnAddr / returnBank (one level only, a second call overwrites it), sets scriptBank and goes on at the target in the same frame. COP_RETURN goes back. |
| $01 | `COP_RETURN` | - | 0 end | no | Goes back to the address stored by COP_CALL_SCRIPT, COP_IF_PAD_ALL_CALL or the talk code and clears it. Without a stored address (returnAddr 0) it does nothing and the script goes on. |
| $02 | `COP_LOOP_BEGIN` | w count | 2 | no | Starts a loop: loopsLeft = count, loopStart = address behind the parameter. The body runs count times. One level only. |
| $03 | `COP_LOOP_END_YIELD` | - | 0 | no / yes | End of a loop body. While rounds are left it ends the frame and the script goes on at loopStart in the next one; after the last round it continues at once. |
| $04 | `COP_LOOP_END` | - | 0 | no | End of a loop body without ending the frame: all rounds run in one frame. |
| $05 | `COP_WAIT_FLAG` | w flag | 2 | repeats | Waits until script flag (bits 0-11) is set, or with bit 15 until it is clear. |
| $06 | `COP_GOTO` | l script | 3 end | never continues | Goes on at the target in the same frame and makes it the resume address. |
| $07 | `COP_SET_FLAG` | w flag | 2 | no | Sets (bit 15 = 1) or clears (bit 15 = 0) script flag bits 0-11. |
| $08 | `COP_IF_FLAG` | w flag, w target | 4 | no | Jumps to target when the flag is set (bit 15 = 1) or clear (bit 15 = 0). |
| $09 | `COP_IF_FLAGS` | w flag.., w target | list | no | Flag expression, evaluated from left to right, then a branch. Each word holds a flag number (bits 0-11) and says how the next one is joined: $4000 or, $2000 and, $1000 exclusive or. The word without these bits is the last; its bit 15 negates the result. Jumps to target when the result is true. Once an "and" or "exclusive or" gives false the rest of the list is skipped and counts as false. |
| $0A | `COP_IF_MAP` | w map, w target | 4 | no | Jumps when currentMap is map; with bit 15 when it is not. |
| $0B | `COP_IF_RETURN_MAP` | w map, w target | 4 | no | Like COP_IF_MAP for returnMap (7E:0600). |
| $0C | `COP_IF_PLAYER_IN_TILES` | b facing, b x1, b y1, b x2, b y2, w target | 7 | no | Jumps when the player stands in the rectangle x1*16..x2*16, y1*16..y2*16 (both ends included; player x and player y - 8) and faces the given way ($7F = any). Bit 7 of the first byte reverses the test. Tile numbers are signed bytes. |
| $0D | `COP_IF_PLAYER_NEAR` | b facing, b x1, b y1, b x2, b y2, w target | 7 | no | The same with a rectangle in tiles relative to the actor (its y - 8); a border that would be negative is 0. |
| $0E | `COP_IF_PLAYER_IN_PIXELS` | b facing, w x1, w y1, w x2, w y2, w target | 11 | no | The same with absolute pixels. |
| $0F | `COP_IF_PLAYER_AT_TILE` | b facing, b x, b y, w target | 5 | no | Jumps when 0 <= x*16 - player x <= 16 and 0 <= y*16 - (player y - 8) <= 16; facing and bit 7 as in COP_IF_PLAYER_IN_TILES. |
| $10 | `COP_IF_PLAYER_AT_OFFSET` | b facing, b dx, b dy, w target | 5 | no | The same around the actor: 0 <= actor x + dx*16 + 8 - player x <= 16 and 0 <= actor y + dy*16 - (player y - 8) <= 16. |
| $11 | `COP_IF_ACTOR_IN_TILES` | b actor, b facing, b x1, b y1, b x2, b y2, w target | 8 | no | COP_IF_PLAYER_IN_TILES for actor record number actor; rows are compared as y*16 + 8 with the record's y. |
| $12 | `COP_IF_ACTOR_NEAR` | b actor, b facing, b x1, b y1, b x2, b y2, w target | 8 | no | Meant as the relative form of COP_IF_ACTOR_IN_TILES. Original bug: X already points at the other record, so the record is compared with a rectangle around itself; the result depends only on the parameters and its facing. |
| $13 | `COP_PLACE_AT_TILE` | b x, b y, b facing | 3 | no | Moves the actor to x*16 + 8, y*16 and turns it; frees the map cells it stood on. Facing left sets the horizontal flip, every other clears it. |
| $14 | `COP_CHANGE_MAP` | w map, b kind, b arrival, w x, w y | 8 | no | Requests a map change: nextMap, mapChangeKind, arrivalAnim, arrivalX, arrivalY. The main loop carries it out. |
| $15 | `COP_CHANGE_MAP_BY_TABLE` | - | 0 | no | The same from record number 7F:101E (low byte) of the table at 8D:B90A (8 bytes: map, kind, arrival, x, y); number 0 does nothing. |
| $16 | `COP_SET_RETURN_PLACE2` | w map, b facing, w x, w y | 7 | no | Stores a place in the second return record (7E:0608). |
| $17 | `COP_ENTER_WORLD_MAP5` | b place, w x, w y | 5 | no | worldPlace5 = place, sets flag $0F3 and requests map 5 with kind 1, arrival 0. |
| $18 | `COP_ENTER_WORLD_MAP2` | b place, b arrival, w x, w y | 6 | no | worldPlace2 = place, sets flag $0F2 and requests map 2 with kind 1. |
| $19 | `COP_SET_RETURN_PLACES` | w map, b facing, w x, w y, w map2, b facing2, w x2, w y2 | 14 | no | Fills both return records (7E:0600 and 7E:0608). |
| $1A | `COP_CHOICE` | b menu, w table | 3 end | never continues | Lets the player choose in the open text window; the game stands still meanwhile (nested frames). Goes on at table[choice]; choice 0 = cancelled. table is in the script's bank. |
| $1B | `COP_SHOW_TEXT` | w text | 2 | repeats | Starts text in window stream 1 (bank of the script) and goes on at once. Waits first until no menu is open, stream 1 is free and no song is loading. Swallows the held buttons (padIgnore). |
| $1C | `COP_SHOW_TEXT_FAR` | b bank, w text | 3 | repeats | COP_SHOW_TEXT with a bank. |
| $1D | `COP_START_TEXT` | w text | 2 | no | COP_SHOW_TEXT without waiting. |
| $1E | `COP_START_TEXT_FAR` | b bank, w text | 3 | no | COP_SHOW_TEXT_FAR without waiting. |
| $1F | `COP_RUN_TEXT` | - | 0 | no | Runs text stream 1 to its end inside this call: the world stands still, only nested frames run (Frame_RunNestedMenu), this actor not even in those. All buttons are enabled for that time. |
| $20 | `COP_WAIT_TEXT` | - | 0 | repeats | Runs text stream 1 to its end, one step a frame, while the world goes on. |
| $21 | `COP_SET_TALK_SCRIPT` | w code | 2 | no | talkRoutine = code: routine in the actor's bank called (it ends with RTL) when the player talks to the actor; 0 = none. |
| $22 | `COP_SWITCH_PARAM` | b first, b last, w target.. | 2 + table | no | Jumps to target number spawnParam - first; a value above last goes on behind the list. A value below first reads in front of it. |
| $23 | `COP_FACE_TALKING_PLAYER` | w target | 2 | no / yes | If the actor is on screen and the player stands within a tile of it and looks at it, and 7E:0999 is 0: turns to the player, starts the standing animation of that side (0 down, 1 up, 2 side; left = flipped), sets AF2_TURNED, makes target the resume address and ends the frame. Otherwise clears AF2_TURNED and continues. |
| $24 | `COP_FACE_TALKING_PLAYER_ANIM` | b anim, w target | 3 | no / yes | The same with the animations anim + 0, 1, 2; bit 7 = never touch the flip bit. |
| $25 | `COP_RANDOM` | - | 0 | no | Advances the random generator; the result is in the low byte of randomState (7E:0408). |
| $26 | `COP_WANDER` | b xmin, b xmax, b ymin, b ymax | 4 | no | Takes a random decision: one step in a random direction (animations 3, 4, 5, 5) or a pause (0, 1, 2, 2), inside the tile rectangle and only onto free cells. Speed and length of the pause come from wanderStyle. Sets animation, velocity and loopCount for COP_ANIM_LOOP_WAIT; frees the cells the actor stood on when it walks. |
| $27 | `COP_WANDER_ANIM` | b walk, b idle, b xmin, b xmax, b ymin, b ymax | 6 | no | COP_WANDER with the walk animations at walk + 0, 1, 2 and the pause animations at idle + 0, 1, 2. |
| $28 | `COP_SET_WANDER_STYLE` | b style | 1 | no | wanderStyle = style: bits 0-1 the pause (0: 16 rounds of the idle animation, 1: 8, 2: 1, 3: one round of the walk animation on the spot), bits 2-3 the walking speed (0-2; the table has no row 3). |
| $29 | `COP_ENABLE_BUTTONS` | w mask | 2 | no | Clears mask in padDisabled. |
| $2A | `COP_DISABLE_BUTTONS` | w mask | 2 | no | Sets mask in padDisabled and clears it in padHeld. |
| $2B | `COP_IF_PAD_ALL` | w mask, w target | 4 | no | Jumps when all buttons of mask are down. Mask bit 0: and only on maps with MAPF_ACTION. |
| $2C | `COP_IF_PAD_NONE` | w mask, w target | 4 | no | Jumps when no button of mask is down. Mask bit 0: jumps also on maps without MAPF_ACTION. |
| $2D | `COP_IF_PAD_ALL_CALL` | w mask, w return, l script | 7 | no | When all buttons of mask are down: COP_CALL_SCRIPT to script with return as the return address. |
| $2E | `COP_IF_PAD_ANY` | w mask, w target | 4 | no | Jumps when any button of mask is down. |
| $2F | `COP_IF_PAD_NOT_ANY` | w mask, w target | 4 | no | Jumps when no button of mask is down. |
| $30 | `COP_PLAY_SONG` | b song | 1 | no | Starts an actor right behind this one that stops the music and loads and starts the song (8D:950A). |
| $31 | `COP_PLAY_SONG_B` | b song | 1 | no | The same with the actor script 8D:94C5 (APU command $F1 instead of $F0). |
| $32 | `COP_PLAY_MAP_SONG` | b song | 1 | no | COP_PLAY_SONG for song + 1 and keeps song in mapSong; $FF plays mapSong again. |
| $33 | `COP_WAIT_SONG` | - | 0 | yes | Waits until the song is uploaded (songRequest = $FFFF), then two more frames. |
| $34 | `COP_APU_COMMAND_F5` | b value | 1 | no | Sends command $F5 with value to the sound program at once. |
| $35 | `COP_APU_COMMAND_F6` | b value | 1 | no | Sends command $F6 with value to the sound program at once. |
| $36 | `COP_PLAY_SFX` | b sound | 1 | no | soundPort3 = sound (written to APUIO3 by the NMI). |
| $37 | `COP_PLAY_SFX2` | b sound | 1 | no | soundPort2 = sound (APUIO2). |
| $38 | `COP_PLAY_SFX_BOTH` | b sound2, b sound3 | 2 | no | Both sound ports. |
| $39 | `COP_WALK_TO_COLUMN` | b anim, b vel, b x | 3 | no | Compares the actor's x with x*16 + 8. Not there: turns left or right, starts anim and velocity vel, frees the map cells, makes the address behind the parameters the resume address and goes on. There: skips the next 6 bytes (10 with bit 7 of anim), so that a COP_ANIM_WAIT and a COP_GOTO back can follow. |
| $3A | `COP_WALK_TO_ROW` | b anim, b vel, b y | 3 | no | The same for the row y*16; up uses anim + 1 and vel + 1. |
| $3B | `COP_OCCUPY_CELLS` | - | 0 | no | Marks the map cells under the actor's collision box as occupied. |
| $3C | `COP_FREE_CELLS` | - | 0 | no | Clears that mark. |
| $3D | `COP_OCCUPY_CELLS_AT` | b absolute, b x, b y | 3 | no | Marks the cells the actor would cover at x*16, y*16 (absolute != 0) or at that distance from it (0). |
| $3E | `COP_FREE_CELLS_AT` | b absolute, b x, b y | 3 | no | Clears the mark there. |
| $3F | `COP_SET_CELL_ATTR` | b attr, b x, b y | 3 | no | Writes attribute attr (bits 9-14 of the map word, attr * $200) into the cells covered there: distance from the actor, or with bit 7 of attr an absolute place. |
| $40 | `COP_CLEAR_CELL_ATTR` | b absolute, b x, b y | 3 | no | Sets the attribute of the cells there to 0; the occupied mark stays. |
| $41 | `COP_IF_TILE_HERE` | w tile, w target | 4 | no | Jumps when the BG1 metatile (bits 0-8) under the actor is tile. |
| $42 | `COP_IF_TILE_AT` | b dx, b dy, w tile, w target | 6 | no | The same dx, dy tiles away. |
| $43 | `COP_SET_TILE` | b x, b y, w tile | 4 | repeats | Puts metatile bits 0-8 at tile x, y of BG1, or of BG2 with $0200. Bits 10-15: frames to wait afterwards (0 = go on at once). Waits a frame when the tile queue is full. |
| $44 | `COP_SET_TILE_AT` | b dx, b dy, w tile | 4 | repeats | The same at a distance from the actor. |
| $45 | `COP_RESTORE_TILE` | - | 0 | repeats | Puts BG1 metatile 7F:201A at the actor's own cell. |
| $46 | `COP_COPY_TILE_BLOCK` | b lastColumn, b lastRow, b sx, b sy, b dx, b dy, b wait | 7 | repeats | Copies a block of metatiles, one row a frame. lastRow = (rows - 1) * 16. 7F:201A must be 0 before (row * 16), 7F:201B chooses the source: 0 BG1, 2 (or any below $80) BG2, $80 and up the store at 7E:C000 (bits 0-1 of it 0: to BG1, else to BG2). At the end wait = b wait. |
| $47 | `COP_DELETE_IF_FLAGS` | w flag.. | list | no | COP_IF_FLAGS that deletes the actor when the expression is true. |
| $48 | `COP_DELETE_IF_FLAG` | w flag | 2 | no | Deletes the actor when the flag is set (bit 15 = 1) or clear (bit 15 = 0). |
| $49 | `COP_DELETE_IF_MAP` | w map | 2 | no | Deletes the actor when currentMap is map; with bit 15 when it is not. |
| $4A | `COP_IF_VAR` | b var, w bcd, w target | 5 | no | Compares the BCD word at gameVars + (var & $3F), a byte offset: jumps when equal; with $40 when the variable is less, with $80 when it is greater. |
| $4B | `COP_CHANGE_VAR` | b var, w bcd | 3 | no | Changes the BCD word at gameVars + (var & $3F), a byte offset. Bits of var: none = set to bcd, $80 = add (at most 9999), $40 = subtract (at least 0). |
| $4C | `COP_IF_VAR2` | b var, w bcd, w target | 5 | no | COP_IF_VAR for the words at 7F:8160. |
| $4D | `COP_CHANGE_VAR2` | b var, w bcd | 3 | no | COP_CHANGE_VAR for the words at 7F:8160. |
| $4E | `COP_ADD_HDMA` | l table, b register | 4 | no | Adds an HDMA channel (direct table) for this frame. |
| $4F | `COP_ADD_HDMA_INDIRECT` | l table, b register | 4 | no | Adds an HDMA channel with an indirect table for this frame. |
| $50 | `COP_WAVE_INIT` | w buffer, b lines | 3 | no | (task) Builds two repeating HDMA tables of lines-high strips at 7E:buffer and buffer + $200 whose data lies at buffer + $100 and + $300; prepares COP_WAVE_STEP. |
| $51 | `COP_WAVE_ROWS_X` | b layer | 1 | no | (task) Computes the horizontal wave of BG1 (0) or BG2 (2) at 7E:6800 when TF_WAVE of the task is set, and clears that flag; step = 7F:010C and height = 7F:010A of the task; moves its HDMA table 7E:46B0 on with frameCounter. |
| $52 | `COP_WAVE_ROWS_Y` | b layer | 1 | no | (task) The same for the vertical wave at 7E:6C00, table 7E:46CA. |
| $53 | `COP_WAVE_STEP` | b frames, b layer | 2 | no | (task) Recomputes both data tables of COP_WAVE_INIT around the camera position of the layer (bit 7: of 7E:4500 / 4504); the phase moves on every frames + 1 calls. |
| $54 | `COP_GIVE_ITEM` | b item, w target | 3 | no | Adds one item to the inventory; jumps when there is no room. |
| $55 | `COP_TAKE_ITEM` | b item | 1 | no | Removes one of the item. |
| $56 | `COP_IF_NO_ROOM_FOR_ITEM` | b item, w target | 3 | no | Jumps when the item could not be added (9 owned, or no free place). |
| $57 | `COP_IF_HAS_ITEM` | b item, w target | 3 | no | Jumps when the item is owned; A = its count at the target. |
| $58 | `COP_IF_ITEM_SELECTED` | b item, w target | 3 | no | Jumps when activeItem is item. |
| $59 | `COP_WAIT_ON_SCREEN` | b frames | 1 | repeats | While the actor is off the screen: sleeps for that many frames and tests again. |
| $5A | `COP_COPY_PALETTE` | b bank, w source, b color, b count | 5 | no | Copies count colours to paletteBuffer from colour number color on. |
| $5B | `COP_DECOMPRESS` | l source, w dest | 5 | no | Unpacks source to 7E:dest. |
| $5C | `COP_ADD_MONEY` | l bcd | 3 | no | Adds to the money. |
| $5D | `COP_PAY_MONEY` | l bcd, w target | 5 | no | Takes the amount; jumps, with the money unchanged, when it is not there. |
| $5E | `COP_IF_MONEY` | l bcd, b cond, w target | 6 | no | Jumps when the money is equal (cond 0), less ($40) or greater ($80). |
| $5F | `COP_SWITCH_PLAYER_FACING` | w down, w up, w left, w right | 8 | no | Jumps by playerFacing; a value above 3 continues. |
| $60 | `COP_GIVE_ITEM_POSE` | b item, w hideTime, b song | 4 | no | Adds the item, lets the player hold it up (player script 84:BEA2, controller parked at 84:B7E3), stunTimer of the player = hideTime, then as COP_PLAY_SONG. |
| $61 | `COP_IF_PAD_DIR_MOVE_PLAYER` | b dir, b straight, b minus, b plus, w target | 6 | no | If the pad points to dir (0 down, 1 up, 2 left, 3 right): gives the player velocity straight, or minus / plus when up / down (for left, right) or left / right (for up, down) is held as well, and jumps. A running equal velocity is not restarted. |
| $62 | `COP_SET_STUN_TIMER` | b frames | 1 | no | stunTimer = frames (positive: AF_FROZEN is cleared at its end). |
| $63 | `COP_WINDOW_EFFECT_ACTOR` | b kind, b size | 2 | no | Starts one of four window effect tasks (87:A418, A43A, A614, A636) for this actor; windowEffectSize = size, windowEffectActor = the actor. Y = task. |
| $64 | `COP_WINDOW_EFFECT` | b kind, b size | 2 | no | The same with 87:A206 (0) or A228 (else). |
| $65 | `COP_SET_HIT_SCRIPTS` | w onHit, l onBreak | 5 | no | Makes the actor an object without stats that can be hit: AF_ENEMY, statRecord = 0, onHitScript (hit without effect) and breakScript (EV_BREAK, COP_RUN_BREAK_SCRIPT). |
| $66 | `COP_RUN_BREAK_SCRIPT` | - | 0 end | never continues | Goes on at breakScript in the same frame. |
| $67 | `COP_LOAD_CIRCLE` | b shape | 1 | no | Loads the shape of the round window (8D:B038, 4 bytes each). |
| $68 | `COP_CIRCLE_AT_ACTOR_LOOP` | - | 0 end | repeats | Draws the round window around the actor every frame; never goes on by itself. |
| $69 | `COP_CIRCLE_AT_ACTOR` | - | 0 | no | Draws the round window around the actor for this frame. |
| $6A | `COP_START_CIRCLE` | b shape, b growth | 2 | no | Loads the shape, a polygon, and starts a task (8D:AFA1) that draws it around the actor and turns it by growth steps every frame. Y = task. Runs into BRK when no task is free. |
| $6B | `COP_SHOW_TEXT2` | w text | 2 | repeats | Starts text in stream 2 (sprite text) and goes on; waits while it is busy or a menu is open. Swallows A and B. |
| $6C | `COP_SHOW_TEXT2_FAR` | b bank, w text | 3 | repeats | The same with a bank. |
| $6D | `COP_RUN_TEXT2` | - | 0 | no | COP_RUN_TEXT for stream 2. |
| $6E | `COP_WAIT_TEXT2` | - | 0 | repeats | COP_WAIT_TEXT for stream 2. |
| $6F | `COP_SHAKE_SCREEN` | - | 0 | repeats | Shakes both layers for 7F:201A frames (adds 1, 0, 2, 0 to the camera targets in turn). |
| $70 | `COP_FOLLOW_ACTOR` | w cell, w anims | 4 | no | Moves the actor one step after the actor whose record number stands in the word at cell, on its trail; anims = table of animation numbers by direction. Its own address stays the resume address, so it runs again after the next end of the frame; it does not end the frame itself. |
| $71 | `COP_IF_PLAYER_BUSY` | w requests, w states, w target | 6 | no | Jumps when the player's events are locked, AF_INACTIVE is set or AF_COLLIDES clear in the player's flags, or a bit of requests is set in playerRequest or of states in playerState. |
| $72 | `COP_START_BEAM` | w type, b size | 3 | no | Starts a window task (87:A916 with $0004, 87:A922, or 87:A94C with $0010) that follows the actor; beamSize = size. Y = task. |
| $73 | `COP_RAMP_BEAM` | b delta, w limit | 3 | repeats | beamSize += delta every frame until it reaches limit. |
| $74 | `COP_SET_SPELL_REACTION` | b spell, w action | 3 | no | What happens to this actor when spell number spell is cast: action below $8000 = script flag to set, else script in the actor's bank. |
| $75 | `COP_SET_TALK_TEXT` | w flag, w choice | 4 | no | Other answer when talked to while flag is set (flag 0: never): choice 0-3 = one of the common short answers, choice from $8000 on = the address of another talk routine in the bank of the script, run instead of talkRoutine. |
| $76 | `COP_WRITE_PPU` | b register, b value | 2 | no | Queues value for PPU register $21xx; counted in ppuQueueLost when 16 entries are waiting. |
| $77 | `COP_SHOW_NUMBER2` | - | 0 | no | Number popping up from the actor (script 87:A1BB), value 7F:201A in BCD, OAM attribute $3800. |
| $78 | `COP_WRITE_PPU_VAR` | b register | 1 | no | COP_WRITE_PPU with the value in 7E:0000. |
| $79-$7F | - | | | | Not used: the table holds $FFFF. |
| $80 | `COP_ANIM` | b anim | 1 | no | anim = number, starts it at step 0 and clears the restart velocity lists. |
| $81 | `COP_ANIM_VEL` | b anim | 1 | no | The same with velocity number anim. |
| $82 | `COP_ANIM_VEL2` | b anim, b vel | 2 | no | The same with velocity number vel. |
| $83 | `COP_ANIM_GFX` | b anim, b set | 2 | no | COP_ANIM and graphics set number set (table 80:A24F: frame set for frameSet / frameSetBank). |
| $84 | `COP_ANIM_VEL_GFX` | b anim, b vel, b set | 3 | no | COP_ANIM_VEL2 and graphics set. |
| $85 | `COP_ANIM_LOOP` | b loops, b anim | 2 | no | loopCount = loops, then COP_ANIM. For COP_ANIM_LOOP_WAIT. |
| $86 | `COP_ANIM_VEL_LOOP` | b loops, b anim | 2 | no | loopCount, then COP_ANIM_VEL. |
| $87 | `COP_ANIM_VEL2_LOOP` | b loops, b anim, b vel | 3 | no | loopCount, then COP_ANIM_VEL2. |
| $88 | `COP_ANIM_GFX_LOOP` | b loops, b anim, b set | 3 | no | loopCount, then COP_ANIM_GFX. |
| $89 | `COP_ANIM_VEL_GFX_LOOP` | b loops, b anim, b vel, b set | 4 | no | loopCount, then COP_ANIM_VEL_GFX. |
| $8A | `COP_PAL_ANIM` | b anim | 1 | yes | (task) Starts palette animation anim and shows its first step. |
| $8B | `COP_PAL_ANIM_LOOP` | b loops, b anim | 2 | yes | (task) The same with a loop count for COP_PAL_ANIM_LOOP_WAIT. |
| $8C | `COP_TILE_ANIM` | b anim | 1 | yes | (task) Starts tile animation anim and queues its first step. |
| $8D | `COP_TILE_ANIM_LOOP` | b loops, b anim | 2 | yes | (task) The same with a loop count for COP_TILE_ANIM_LOOP_WAIT. |
| $8E | `COP_ANIM_WAIT` | - | 0 | repeats | Shows the next step of the animation and waits for its time, until the animation has ended. |
| $8F | `COP_ANIM_LOOP_WAIT` | - | 0 | repeats | COP_ANIM_WAIT until loopCount rounds are done; the velocity lists start again with each round. |
| $90 | `COP_MOVE_WAIT` | - | 0 | repeats | Repeats the animation until both velocity lists have ended (they do not loop meanwhile). |
| $91 | `COP_ANIM_FOREVER` | - | 0 end | never continues | Repeats the animation for ever. |
| $92 | `COP_ANIM_UNTIL_OFF_SCREEN` | - | 0 end | never continues | Repeats the animation; at the end of a round off the screen the actor is deleted. |
| $93 | `COP_PAL_ANIM_WAIT` | - | 0 | repeats | (task) Runs the palette animation to its end. |
| $94 | `COP_PAL_ANIM_LOOP_WAIT` | - | 0 | repeats | (task) Runs it for the loop count. |
| $95 | `COP_TILE_ANIM_WAIT` | - | 0 | repeats | (task) Runs the tile animation to its end. |
| $96 | `COP_TILE_ANIM_LOOP_WAIT` | - | 0 | repeats | (task) Runs it for the loop count. |
| $97 | `COP_FADE_TO_PALETTE` | l palette, w bytes, w offset, b wait | 8 | no | Moves bytes / 2 colours of paletteBuffer from byte offset on one step nearer to palette and sets wait. |
| $98 | `COP_ADD_TO_PALETTE` | w red, w green, w blue, w bytes, w offset | 10 | no | Adds signed amounts (each in the place of its component) to bytes / 2 colours, with limits. |
| $99 | `COP_SPAWN_FIRST` | l script, w flags | 5 | no | New actor at the head of the list. Sets no parent. |
| $9A | `COP_SPAWN_BEFORE` | l script | 3 | no | New actor in the list in front of this one, as its child. |
| $9B | `COP_SPAWN_BEFORE_FLAGS` | l script, w flags | 5 | no | The same with flags. |
| $9C | `COP_SPAWN_BEFORE_AT` | l script, w dx, w dy | 7 | no | The same at a distance; dx is mirrored when this actor is flipped. |
| $9D | `COP_SPAWN_BEFORE_AT_FLAGS` | l script, w dx, w dy, w flags | 9 | no | Both. |
| $9E | `COP_SPAWN_BEFORE_POS` | l script, w x, w y | 7 | no | The same at an absolute place. |
| $9F | `COP_SPAWN_BEFORE_POS_FLAGS` | l script, w x, w y, w flags | 9 | no | Both. |
| $A0 | `COP_SPAWN_LAST` | l script, w flags | 5 | no | New actor at the end of the list, as a child. |
| $A1 | `COP_SPAWN_AFTER` | l script | 3 | no | New actor in the list behind this one, as its child. |
| $A2 | `COP_SPAWN_AFTER_FLAGS` | l script, w flags | 5 | no | The same with flags. |
| $A3 | `COP_SPAWN_AFTER_AT` | l script, w dx, w dy | 7 | no | The same at a distance; dx is mirrored when this actor is flipped. |
| $A4 | `COP_SPAWN_AFTER_AT_FLAGS` | l script, w dx, w dy, w flags | 9 | no | Both. |
| $A5 | `COP_SPAWN_AFTER_POS` | l script, w x, w y | 7 | no | The same at an absolute place. |
| $A6 | `COP_SPAWN_AFTER_POS_FLAGS` | l script, w x, w y, w flags | 9 | no | Both. |
| $A7 | `COP_DELETE` | - | 0 | no | Frees the actor record. The script goes on and must end with RTL without using the record. |
| $A8 | `COP_DELETE_CHILDREN` | b keepSelf | 1 | no | Deletes the children that follow this actor in the list without a gap and its tasks with TF_DIES_WITH_ACTOR; keepSelf = 0: the actor as well. |
| $A9 | `COP_TASK_FIRST` | l script | 3 | no | New task at the head of the task list, run in the early pass. Original bug: without a free task the parameters are not skipped. |
| $AA | `COP_TASK` | l script | 3 | no | New task at the end of the list, flags TF_LATE. Y = task. |
| $AB | `COP_TASK_FLAGS` | l script, w flags | 5 | no | The same with flags or TF_LATE. |
| $AC | `COP_TASK_PARAM` | b param, l script | 4 | no | COP_TASK with loopCount of the task = param. |
| $AD | `COP_TASK_PARAM_FLAGS` | b param, l script, w flags | 6 | no | Both. |
| $AE | `COP_DELETE_TASK` | - | 0 | no | (task) Frees the task; the script must end with RTL. |
| $AF | `COP_SET_VELOCITY` | b vel | 1 | no | Starts velocity number vel (velocity lists of both axes). |
| $B0 | `COP_SET_VELOCITY_TABLE` | b table [, l lists] | 1 or 4 | no | Velocity table: 7F:4000 + table * $1000, or with table = $FF the lists at the ROM address that follows, relative to it. |
| $B1 | `COP_MOVE_X` | w dx | 2 | no | x += dx, mirrored when the actor is flipped. |
| $B2 | `COP_MOVE_Y` | w dy | 2 | no | y += dy. |
| $B3 | `COP_MOVE_XY` | w dx, w dy | 4 | no | Both. |
| $B4 | `COP_FLIP_VON` | - | 0 | no | Sets the vertical flip. |
| $B5 | `COP_FLIP_VOFF` | - | 0 | no | Clears the vertical flip. |
| $B6 | `COP_FLIP_HOFF` | - | 0 | no | Clears the horizontal flip. |
| $B7 | `COP_FLIP_HON` | - | 0 | no | Sets the horizontal flip. |
| $B8 | `COP_TOGGLE_FLIP_H` | - | 0 | no | Reverses the horizontal flip. |
| $B9 | `COP_TOGGLE_FLIP_V` | - | 0 | no | Reverses the vertical flip. |
| $BA | `COP_SET_PRIORITY` | b bits | 1 | no | Sprite priority: bits 4-5 of the byte become bits 12-13 of oamAttr. |
| $BB | `COP_SET_PALETTE` | b bits | 1 | no | Sprite palette: bits 1-3 of the byte become bits 9-11 of oamAttr. |
| $BC | `COP_LABEL` | - | 0 | no | Makes this place the resume address and goes on. The code behind it runs again every frame until an RTL-ending part moves on. |
| $BD | `COP_YIELD` | - | 0 | yes | Ends the frame; the script goes on here in the next one. |
| $BE | `COP_GOTO_WAIT` | l script, w frames | 5 end | never continues | Ends the frame and goes on at script after frames more frames. |
| $BF | `COP_GOTO_YIELD` | l script | 3 end | never continues | Ends the frame and goes on at script in the next one. |
| $C0 | `COP_SET_RESUME` | l script | 3 | no | Makes script the resume address; this frame goes on behind the parameters. |
| $C1 | `COP_WAIT` | w frames | 2 | yes | Ends the frame and sleeps for frames more frames. |
| $C2 | `COP_IF_BLOCKED_UP` | w target | 2 | no | Jumps when the cells above the actor's collision box are blocked. On the world map (SCROLL_WORLD) the player's record would also take the parameters of COP_IF_PLAYER_BLOCKED_UP. |
| $C3 | `COP_IF_BLOCKED_DOWN` | w target | 2 | no | The same below. |
| $C4 | `COP_IF_BLOCKED_LEFT` | w target | 2 | no | The same on the left. |
| $C5 | `COP_IF_BLOCKED_RIGHT` | w target | 2 | no | The same on the right. |
| $C6 | `COP_TEST_CELLS` | - | 0 | no | Reads the tile types under the actor's collision box (world map: the tile under the player). The result stays in 7E:003E: the first type above 1, or the last read. |
| $C7 | `COP_IF_PLAYER_BLOCKED_UP` | w target [, w left, w right, w landing] | 8 or 2 | no | Jumps when the way of the player is blocked above (types of 80:E85C). On the world map three more words follow: jumps when only the left or only the right half is free, and, if not 0, for a landing tile ($88-$8F). |
| $C8 | `COP_IF_PLAYER_BLOCKED_DOWN` | w target [, w left, w right, w landing] | 8 or 2 | no | The same below. |
| $C9 | `COP_IF_PLAYER_BLOCKED_LEFT` | w target [, w up, w down, w landing] | 8 or 2 | no | The same on the left; the halves are above and below. |
| $CA | `COP_IF_PLAYER_BLOCKED_RIGHT` | w target [, w up, w down, w landing] | 8 or 2 | no | The same on the right. |
| $CB | `COP_SET_PLAYER_SCRIPT` | b mode, l script | 4 | no | Mode bit 0 = 1: new script for the player's controller. 0: new script for the player's own record, clearing its event scripts, with mode in playerMoveModes (what a blocked way may start) and the player's palette (bit 1: 3, else 0). Both start in the next pass. |
| $CC | `COP_MOVE_TO_INIT` | b more, b anim, b speed, b limit, b vel | 5 | no | Prepares a straight move from here to workX, workY (7F:2004, 2006; set them first) with animation anim, speed pixels a frame along the longer axis. more: times the distance is travelled again beyond the target; limit: frames of one distance at most (0 or from $80 on = no limit); vel: velocity number, $FF = none. |
| $CD | `COP_MOVE_TO_STEP` | - | 0 | repeats | One step of it; at the end it ends the frame once more and goes on. |
| $CE | `COP_CHASE_INIT` | w frames, w unused, w cell, b turnTime, w speed / w again, w frames, w speed | 9 or 6 | no | Prepares the pursuit of the actor whose record number stands in the word at cell: frames its length (negative = no end), turnTime frames flown straight after each aim, speed (low byte) and pause (high byte). The short form, with 0 in the first word (again), resumes a pursuit with new values. |
| $CF | `COP_CHASE_STEP` | - | 0 | repeats | One step of the pursuit (87:C0D6). |
| $D0 | `COP_ORBIT_INIT` | w anim, w cell, w dx, w dy, w angle, w radius, b angleStep, b radiusStep, w until | 16 | no | Prepares a circle around the actor whose record number stands in the word at cell (cell 0 = the parent), centre moved by dx, dy. Both steps are signed, angleStep counts double. until = number of frames, or bit 15 + the radius to reach. |
| $D1 | `COP_ORBIT_STEP` | - | 0 | repeats | One step of it, until the end condition. |
| $D2 | `COP_IF_PLAYER_IN_SIGHT` | b beside, b ahead, b facing, w target | 5 | no | Jumps when the player is at most ahead pixels in front of the actor and beside pixels to the side. facing: 0 = only if they face each other, 1 = only if not, $7F = always. |
| $D3 | `COP_SWITCH_PLAYER_X` | w near, w left, w middle, w right | 8 end | never continues | Jumps by the player's x: more than near pixels to the left, within, or to the right. |
| $D4 | `COP_SWITCH_PLAYER_Y` | w near, w above, w middle, w below | 8 end | never continues | The same for y. |
| $D5 | `COP_SHOW_NUMBER` | b dy, b attr | 2 | no | Number popping up from the actor (script 87:A17C), dy pixels lower, OAM attribute attr, value 7F:201A in BCD. |
| $D6 | `COP_IF_PLAYER_WITHIN` | b distance, w target | 3 | no | Jumps when the player is at most distance pixels away on both axes. |
| $D7 | `COP_SWITCH_PLAYER_AXIS` | w horizontal, w vertical | 4 end | never continues | Jumps by the axis on which the player is farther away (equal: vertical). |
| $D8 | `COP_SET_FRAME_SET` | l frames | 3 | no | frameSet / frameSetBank = frames; clears bit 8 of oamAttr. |
| $D9 | `COP_SET_STATS` | b monster | 1 | no | statRecord = entry of the monster table (8D:BCC3) and hp = its full value; with bit 7 hp stays. |
| $DA | `COP_SET_WALL_SCRIPTS` | w script | 2 | no | The same script for all four walls (onWallLeft, onWallRight, onWallUp, onWallDown). |
| $DB | `COP_STEP_TO_PLAYER` | b walk, b idle, b vel, w flag, w target | 7 | no | Takes one step towards the player: animation walk + 0, 1, 2 (down, up, side) with velocity vel + 8, 9, 0. Near enough or blocked: stands with idle + side and loopCount 10. Goes on behind the parameters (resume address), or jumps when the flag is set or the actor is off the screen. |
| $DC | `COP_MOVE_CAMERA` | b again, b absolute, b x, b y, b vel | 5 | repeats | Moves the camera to tile x, y (absolute) or by that distance, with a helper actor (script 87:C9A2) kept in 7F:2000. again = 0 creates it, else waits for it and gives it a new target. |
| $DD | `COP_MOVE_CAMERA_TARGET` | b again, b absolute [, b x0, b y0], b x, b y, b vel | 5 or 7 | repeats | The same with an invisible actor that the camera follows (script 87:C91D). With again = 0 the start place x0, y0 follows. |
| $DE | `COP_END_CAMERA_MOVE` | b vel | 1 | repeats | Waits for the helper, sends it back to where it began with velocity vel, waits again and goes on; the helper then deletes itself. |
| $DF | `COP_START_PLAYER_SCRIPT` | l script | 3 | repeats | Waits until no menu and no spell runs (playerState & $0810 = 0), then gives the player's record this script, parks the controller (84:B7E3), playerMoveModes = 0 and drops what the player carries. |
| $E0 | `COP_TILE_ANIM_HIGH` | b anim | 1 | yes | (task) COP_TILE_ANIM with $4000 added to the VRAM address. |
| $E1 | `COP_TILE_ANIM_HIGH_LOOP` | b loops, b anim | 2 | yes | (task) COP_TILE_ANIM_LOOP likewise. |
| $E2 | `COP_TILE_ANIM_HIGH_WAIT` | - | 0 | repeats | (task) COP_TILE_ANIM_WAIT likewise. |
| $E3 | `COP_TILE_ANIM_HIGH_LOOP_WAIT` | - | 0 | repeats | (task) COP_TILE_ANIM_LOOP_WAIT likewise. |
| $E4 | `COP_ANIM_WAIT_LIVE` | - | 0 | repeats | COP_ANIM_WAIT that counts the step time itself (animTimer), so that the script runs in every frame. |
| $E5 | `COP_ANIM_LOOP_WAIT_LIVE` | - | 0 | repeats | COP_ANIM_LOOP_WAIT likewise. |
| $E6 | `COP_SPAWN_FAMILY` | l script | 3 | no | COP_SPAWN_AFTER as a member of this actor's family (familyRoot). |
| $E7 | `COP_SPAWN_FAMILY_FLAGS` | l script, w flags | 5 | no | COP_SPAWN_AFTER_FLAGS likewise. |
| $E8 | `COP_SPAWN_FAMILY_AT_FLAGS` | l script, w dx, w dy, w flags | 9 | no | COP_SPAWN_AFTER_AT_FLAGS likewise. |
| $E9 | `COP_SPAWN_FAMILY_POS_FLAGS` | l script, w x, w y, w flags | 9 | no | COP_SPAWN_AFTER_POS_FLAGS likewise. |
| $EA | `COP_SPAWN_FAMILY_BEFORE` | l script | 3 | no | COP_SPAWN_BEFORE likewise. |
| $EB | `COP_DELETE_FAMILY` | - | 0 | no | If this actor is the root of a family (parent = $FFFF): deletes all its members. |
| $EC | `COP_CROSS_FADE` | l from, l to, b count, b color | 8 | repeats | One step a frame from palette from to palette to, count colours written at colour color. Set anim (7F:0008) to the number of frames and 7F:000A to 0 first. |
| $ED | `COP_ARC_INIT` | b anim, w dx, w dy | 5 | no | Prepares a flight on a sine arc to the point dx, dy away. |
| $EE | `COP_ARC_STEP` | b step | 1 | repeats | One step of it, step of 128 parts of the way; until it is done or the animation number is $FFFF. |
| $EF | `COP_DELETE_IF_SPELL_OVER` | b spell | 1 | no | Deletes the actor when it is off the screen or activeSpell is not spell. |
