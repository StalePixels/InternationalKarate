# InternationalKarate

A NEX program for the ZX Spectrum Next, written in C for z88dk with zsdcc. It uses
the framework at `lib/gitinit2gameshit` (the `sp_` functions).

## Where to read

- The framework's `README.md`, then `docs/tools.md` and `docs/getting-started.md`.
- One doc per library folder in the framework's `docs/`. Read a folder's doc
  before you call its functions: it gives each function's arguments, the MMU
  slots and registers it changes, the library functions it calls, and where it
  may be linked.

## How this project is built

- `Makefile` is the hand-written build. It includes `banks.mk`.
- `banks.mk` belongs to `sp.py`. Do not edit it; run `sp.py` to change it.
- `src/main.lst` lists the files compiled into main memory. Each bank has
  `src/<bank>/<bank>.lst`. Paths in a `.lst` are relative to the `.lst`.
  A line `@path.lst` takes in another list; `sp.py lib add` writes one for a
  library function with a list of its own (the framework's docs/tools.md).
- `make` builds `build/debug/InternationalKarate.nex`. `make release` builds `build/release/InternationalKarate.nex`,
  with zsdcc's slower, deeper register allocator search. Each type builds only
  what changed in its own folder: change type without `make clean`.

## Use sp.py, not hand edits

`sp.py` is `lib/gitinit2gameshit/tools/sp.py`. Run it from this directory.

- `sp.py bank add NAME NUMBER` makes a 16K bank and adds it to `banks.mk`.
  `sp.py bank add NAME PAGE --page` makes an 8K page instead.
- `sp.py bank list` shows main memory and the banks, with their files.
- `sp.py lib add FUNCTION BANK` adds a library function, and every library
  function it calls, to a list. `BANK` is a bank name, a bank number, a page
  name, or `main`. Read its warnings: they quote the doc rules about where the
  function may be linked.
- `sp.py core set VERSION` states the core version the project requires, for
  example 3.03.03. A framework folder that needs a newer core stops the build.
- `sp.py check` compiles every framework file.
- `sp.py size` lists the bytes that each bank and page uses and has free, after
  a build. With a bank or page name, or `main`, it lists what is in it.
- `sp.py trk compile SONG.spm --out FILE` compiles a song for the music player,
  the framework's `tracker` folder (`docs/tracker.md`).

Your own `.c` files go in the `.lst` of the bank, or of main memory, where they
belong. Code in a bank runs at 0xC000; call it from main memory with `sp_far16`
or `sp_far16_ptr`. Code in a page runs at 0xC000 too; call it with `sp_far8` or
`sp_far8_ptr` (see the framework's `docs/mem.md`).

## The original game

The program reads its graphics and data from the original files on the SD card.

**Nothing of the original goes into git, the NEX or a release zip**: no code, no
data, no picture made from it. `.gitignore` covers the original files and the
finished PNGs. Masks and palettes are tracked.

- `game.cfg` has the original files, their size and CRC32, the server, the
  start-up screen's text and colours, and the place of the loading screen.
  `tools/config.py` checks it and writes `src/config.h`.
- A `.z80` file is unpacked to RAM at start-up, from its `page` in `game.cfg` on.
  A place in it is a place in the unpacked memory, in every table, tool and call.
  `tools/originals.py` gives the tools those bytes.
- `src/spooge.h` has the memory plan, the results and the start-up.
- `src/disk/disk.h` is the interface for the game: load a group of pictures and
  its data, load a palette, find a picture, read any bytes of an original file.
- `gfx/pictures.json` has the tables of the pictures and the data.
  `tools/pack.py` writes `src/disk/pics.h` and `src/disk/regions.h` from it.
  `gfx/README.md` describes the tables, the masks and `tools/masks.py`.
- `spooge.mk` has the build rules for all of these. The `Makefile` includes it.

Do not edit `src/config.h`, `src/disk/pics.h` or `src/disk/regions.h`: `make`
writes them. A change to the tables can change the numbers in them.

The pages `boot` (40) and `disk` (41) run at 0xC000. Main memory calls them with
`sp_far8` and `sp_far8_ptr`, and a request or a file name for them is in main
memory. The start-up runs with interrupts off. `src/boot/net.lst` has the
network functions, and `make` leaves it out when no file has an `nbn_path`.

RAM from page 48 up is the game's. `gfx/pictures.json` gives out the pages that
the original's data and pictures use, and `game.cfg` those of a `.z80`.
`src/spooge.h` has the ones below.

## How the game works

`docs/map.md` describes the original. The rules here come from it, with the same numbers and the same faults. The game never runs the original's code.

| Files | Where | What |
|---|---|---|
| `src/main.c` | main memory | the start-up, the question for the part, the load, then the rules, which never return |
| `src/rules/` | bank 16, and `state.c` in main memory | the rules: scripts, hits, points, the computer, the input, the extra scenes, the bouts, the table |
| `src/game/machine.c` | main memory | keys, the original's bytes, the calls to bank `view` |
| `src/game/fighters.c` | main memory | the sprites and the time |
| `src/game/sound.c` | main memory | the tune, the voices, the noise |
| `src/view/load.c` | bank 17 | makes the rooms, the tiles and the small pictures |
| `src/view/draw.c`, `view.c` | bank 17 | the room, the panel, texts and the judge's words on Layer 2 |
| `src/view/title.c` | bank 17 | the question for the part, the title, the flight |

`src/game/game.h` has the page plan and the layout of the game's own data. The game fits a Next with 1 MB. It loads two pictures at the start and the rest when the part is known. Nothing reads the card after that.

**The rules** change `game` and never the screen. The end of `rules.h` lists what they need from outside. `test/rules/host.c` has another version of that, for a computer. Tables come from the player's file with `ORIG` and `LATE`: the first page of the original is in MMU3 while the rules run, and `LATE` adds the 6 bytes that part 2 is later. No table of the original is in the source.

**Time.** The original has no pace of its own: a pass takes as long as its picture. `fighters.c` works out that time from the frames, in units of 64 T-states of a 48K Spectrum, and takes off one frame of the display at each interrupt. `frame_measure` in `main.c` knows the length of that frame. `pass_wait` lets most of the time go by before the keys are read, and `picture` the rest. `pause_for` is for the longer waits.

**Sprites.** A frame of a fighter is up to 11 tiles of 16x16 pixels with 4 bits for each. Pattern RAM has two halves for them. The next picture's tiles go to the half that is not shown, and all attributes change after an interrupt. A fighter slides to his new place during the pass. The rules know only the new place. Both fighters have the same tiles, with palette offsets 0 and 1. Offset 2 is for what flies, the mark of player 1 and the plane. Index 15 is the shadow, and each room gives it a colour.

**Layer 2** has the room, 256x192 at bank 9. What stands on it for a short time goes to `area_later`, and the next picture of the fighters takes it away. Indexes 0 to 31 are the common colours, in `tools/art/common.py` and `src/view/inside.h`. Each picture loads its own at 32 to 226.

**Sound.** The tune is on the first AY chip, with the original's notes and their length. The voices and the noise are on the speaker at 3.5 MHz, with interrupts off. The noise reads the ROM, and so do the random numbers and the font: the ROM must be in MMU0 and MMU1. The game stands still for each sound, as the original does.

## The pictures

The original has its rooms packed, and the fighters become tiles, so `gfx/pictures.json` has only the two regions. The loading screen has its mask in `gfx/masks/`. For the others:

1. `tools/art/fighters.py`, `rooms.py`, `small.py` and `loading.py` paint the PNGs in `art/`, from the player's file. `own.py` draws the two pictures in `data/` that have nothing of the original.
2. `tools/pack_game.py` writes the masks, the colours and the places of the tiles to `data/game.bin`. Its first lines have the layout.
3. The `Makefile` puts `data/game.bin` after the program in the NEX. `src/view/load.c` reads it, brings the original's pictures to the same plain form as `pack_game.py`, and puts the masks over them.

`pack_game.py` and `load.c` must agree on the plain form. After a change of the number of tiles or cells, change `TILE_COUNT` or `CELL_COUNT` in `src/game/game.h`. After a change of `loading.py`, run `tools/masks.py palette loading art/loading/screen.png` and `tools/masks.py make loading`.

`art/` and `original/` are not in git. The painters make every PNG again.

## Rules for a change

- After a change in `src/rules/`, run `test/rules/rules.py`. After a change of pictures, sprites or time, run `test/next/next.py` and `pictures.py`. `test/README.md` has all of them.
- An index into an array of a 16K bank can make z80asm warn "integer range". The sites with `WORKAROUND(z88dk #3217)` say what to do.
- MMU2 hides the NextZXOS system variables. `load.c` does all its reads before it uses that window.
- `tools/map/items.py` writes `tools/map/map.json`, and `tools/map/check.py` checks it against the file.
