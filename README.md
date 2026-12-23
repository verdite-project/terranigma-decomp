# Terranigma (SNES, Europe): disassembly

A disassembly of *Terranigma* for the Super NES, European release in English, as ca65 assembly source. Assembled and
linked from your own copy of the ROM it gives a file that is byte-identical to that ROM. Work in progress: see
[Where it stands](#where-it-stands).

- **You need your own ROM.** This repository contains no ROM and no game data. Graphics, texts, maps, music and tables are
  extracted from your ROM into the gitignored `assets/` on the first build.
- **It is assembly, not C.** The game was written in 65816 assembly by hand, so there is no C to recover.
- **It is not a patch, a translation or a port.**
- **Licence:** [MIT](LICENSE) for the project's own work (tools, database, documentation, names and comments). It grants
  no rights to the game.

## Requirements

- `Terranigma (Europe)`, headerless, 4,194,304 bytes, SHA-1 `911239b4b21106ae4a284454d345c55554985525`. Other releases are not supported.
- Python 3.11 or newer and a C compiler (`gcc` or `clang`), which builds the assembler once. `make` is optional.
- Only for runs under the emulator ([docs/emulator-runs.md](docs/emulator-runs.md)): Windows, the .NET 8 desktop runtime, `numpy`, and
  Mesen, which `python tools/emu/setup.py` fetches.

## Build

The tools are a git submodule, so clone with `--recursive`. GitHub's "Download ZIP" leaves `toolkit/` empty and does not build.

```
git clone --recursive https://github.com/verdite-project/terranigma-disasm
cd terranigma-disasm
cp /path/to/your/rom.sfc baserom.sfc
python tools/setup.py                                          # once: the pinned assembler and linker
python tools/build.py --build-dir build/x --strict-assets      # must print MATCH
make check                                                     # everything that has to stay true
```

When `toolkit/` is empty (a clone without `--recursive`, a new worktree), and after a pull that changed it: `git submodule update --init`.

`MATCH` means that every byte equals your ROM. `--strict-assets` makes it an error when a range cannot be rebuilt from `assets/`.
To change the game, edit files under `assets/` and build with `--mod`; what each file holds is in [docs/formats/README.md](docs/formats/README.md).

## How it is made

| Place | Holds |
|---|---|
| `db/` | everything known about the game, as text: module map, names, comments, types |
| `build/` | generated source (`build/x/src`) and ROMs; never committed |
| `assets/` | the decoded data; never committed |
| `docs/` | how the game works |
| `tools/formats/` | the codecs: packing, graphics, maps, sound, text, menus, numbers of the fights |
| `toolkit/` | the toolkit [snesdis](https://github.com/verdite-project/snesdis), a git submodule at a fixed commit; not edited here (`python tools/kit.py verify`) |

The source is generated from the ROM and `db/`: change `db/`, not the output. `python tools/show.py <address or name>` shows a routine with its
callers, or every use of a RAM address. The source is sorted in folders: `engine`, `player`, `battle`, `enemy`, `menu`, `maps/<place>` ..; [docs/tour.md](docs/tour.md) has the list.

| Read | For |
|---|---|
| **[docs/tour.md](docs/tour.md)** | **start here:** how the game runs, in one page, and how to find a person, a monster, a map, a text |
| [docs/README.md](docs/README.md) | every page |
| [docs/engine.md](docs/engine.md), [docs/cop-services.md](docs/cop-services.md) | actors, scripts, and the 233 services they call with `COP #n` |
| [docs/actors-spawn.md](docs/actors-spawn.md), [docs/scene.md](docs/scene.md) | what stands on a map, and how a map comes to the screen |
| [docs/player.md](docs/player.md), [docs/battle.md](docs/battle.md), [docs/enemies.md](docs/enemies.md), [docs/menus.md](docs/menus.md) | the player, fights, enemies and bosses, menus |
| [docs/story/README.md](docs/story/README.md) | places, people and events |
| [docs/formats/README.md](docs/formats/README.md) | the data formats |
| [docs/survey.md](docs/survey.md), [docs/emulator-runs.md](docs/emulator-runs.md) | the state of relocation, and the runs that test it |

## Where it stands

| | | Printed by |
|---|---|---|
| ROM | byte-identical | `python tools/build.py --build-dir build/x --strict-assets` |
| Data | 4,347 ranges rebuilt from decoded files | the same |
| Code found | 291,234 bytes | `python tools/dis/trace.py` |
| Names | 24,025 of 25,299 labels | `python tools/lint.py` |

- All code is sorted into modules with names. The labels without a name are branch targets inside routines.
- Calls of the engine (`COP #n`) are one line each, by name: `COP_WAIT 60`, `COP_IF_FLAG SET | FLAG_X, @target`. The services are declared in
  `db/services.txt`. Maps, items, songs and sounds in them are still numbers.
- Code and data can move. On a ROM with everything moved and on one with bytes inserted, all 911 maps, hundreds of them again with other story
  flags, and the menus, items, spells, fights and saved games were compared with the original; on ROMs with the routines and tables of each bank in
  another order, 670 of these jobs. No open fault is known: what differs is timing, or has a known cause (`make sample`, `make milestone`;
  [docs/emulator-runs.md](docs/emulator-runs.md)).
- Many headers rest on reading the code alone; the pages say what was seen in a run.
