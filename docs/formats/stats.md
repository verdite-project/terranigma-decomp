# Numbers of the fights

Codec `stats`, files under `assets/stats`. What the numbers do is in [../battle.md](../battle.md); the comments at the top of each file say what may stand in it.

| File | Range | Record | Holds |
|---|---|---|---|
| `levels.txt` | `Level_Rows` CD:B92A | `LevelRow`, 11 bytes, 51 rows | experience for the level, life, strength, defence, luck |
| `weapons.txt`, `armor.txt` | `Equipment_Rows` CD:BB5B | `EquipmentRow`, 4 bytes, 64 rows | attack or defence, elements, what is added to the player's values |
| | `Bonus_Rows` C5:F68A | `BonusRow`, 4 bytes, 19 rows | the last columns of both files; a row is shared by several items |
| | `Armor_PreventedAilments` CD:BC5B | a word | ailments that the armour keeps away |
| `spells.txt` | `Spell_Rows` CD:BC9B | `SpellRow`, 4 bytes, 10 rows | power and elements of the spells 1-10 |
| `ailments.txt` | `Ailment_Rows` C5:DBF7 | `AilmentRow`, 8 bytes, 16 rows | what an attack can bring besides the damage |
| `monsters.txt` | `Monster_Records` CD:BCC3 | 99 pointers, then `Monster`, $0F + 5 bytes for each attack and the touch | level, life, experience, money, defence, luck, elements, attacks |

```
python tools/formats/stats/cli.py verify       # ROM -> text -> bytes: 7 ranges, all equal; number of levels, monsters, records, attacks
python tools/formats/stats/cli.py extract      # the six files (build.py does it when they are missing)
python tools/formats/stats/editproof.py        # changes a monster's life, builds with --mod, reads the life in the emulator
```

## Editing

Edit the files in a copy of `assets/`, then `python tools/build.py --build-dir build/mine --mod --assets TREE`. A value that does not fit is an error with file and line.

- **Monsters** are listed by their number: the byte behind the address of the frames in the graphics record of an actor, or the operand of `COP_SET_STATS`. The comment under each lists the maps with an actor that has it; monsters which only
  a script sets have no such line. Several numbers on one `monster` line share a record; to give one of them its own, take it out of the line and write a new block.
- **Attack n** of a monster is the nth `attack` line. The number comes from the script of the actor (`ActorHooks::attackKind`), so a line that is taken away must not be used by it; a line more does nothing until a script asks for it.
- **The size may change**: each attack is 5 bytes. A larger table takes its room from the unused end of bank $CD, 156 bytes, and then the code behind it moves: save states of another build do not fit such a ROM.
- **Equipment**: at most 32 different rows of bonuses. Four times `-` means no row at all.
- **Levels**: a new level gives the difference between two rows. A row that is changed alone also changes what the next level gives. The table ends the climb with experience $FFFFFF.
- **Names in the comments** come from the ROM when the files are written. They are not read back.

## Degrees

`resists` and `weak` hold up to five elements with a degree. The game looks at the first element only that attack and monster have in common, from the left. Degrees 2 and 3 do the same; the files write `=quarter` and `=x2` for 2, `=quarter3` and `=x2-3` for 3.
