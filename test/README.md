# Tests

The disk image must be in `original/`, and `art/` must have the pictures, from `tools/art/`. A test stops and names a variable that is missing.

| Variable | |
|---|---|
| `IK_ROM` | the 16K ROM of the 48K Spectrum, as a file |
| `IK_HARNESS` | the folder of pinesy-harness |
| `IK_BUILD` | `release` or `debug`: the NEX for the tests on the Next. `release` is the default |

- `rules/rules.py [NAME ...]` compiles `src/rules` and `rules/original.c` for this computer. `original.c` is a small 48K Spectrum that runs the original's code. Each scenario has keys and changes of memory, and both must have the same state at each picture. Run it first: the others need its files.
- `rules/time.py` fits the time of a pass of the original to its frames. It needs numpy.
- `next/next.py [-60] [NAME ...]` runs the NEX with the same scenarios, at 50 Hz or 60 Hz. It gives the Next's ROM to the rules on this computer, compares the state, and shows the time of a pass beside the original's.
- `next/waits.py NAME ...` compares the longer waits of the logs of `next.py` with the original's.
- `next/pictures.py [NAME ...]` compares snapshots with the art, pixel for pixel.
- `next/work.lua` is a probe for `next/look.sh`. It counts the frames in which the program is late.
- `sound/sounds.py` compares the tune's tones on the AY, and the speaker's changes, with the original.
- `boot/boot.py` starts the NEX beside the disk image and compares Layer 2 with the loading screen. `boot/boot.py download` starts it without, at real speed, and compares the download with `original/`. That needs the internet.
