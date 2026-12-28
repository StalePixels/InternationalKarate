# International Karate Enhancer

A mod for the ZX Spectrum Next of the 1985 Spectrum game International Karate, by System 3. It has 256-colour pictures, hardware sprites that move on every frame, and the tune on the sound chip. The rules, the opponents, the pace and the voices are those of the original. Its start-up is that of [SPO/OGE](https://github.com/StalePixels/SPOOGE).

<img src="docs/screenshots/title.png" width="256" height="192" alt="The loading screen with the big red letters KARATE"> <img src="docs/screenshots/sydney.png" width="256" height="192" alt="A flying kick at the harbour of Sydney"> <img src="docs/screenshots/japan.png" width="256" height="192" alt="A hit in the garden with the pagoda, and the judge says POINT">

## Get the game

The game is on SPUN, the Next's package manager: [International Karate Enhancer](https://spun.nextbestnetwork.com/catalogue/x54f9m). On a Next with SPUN:

```
.spun get x54f9m
```

Or download the [zip](https://spun.nextbestnetwork.com/catalogue/x54f9m/download) and copy its files to a folder on the SD card. The game's page is [www.stalepixels.com/dev/spooge/international_karate](https://www.stalepixels.com/dev/spooge/international_karate/).

## Start it

Open `InternationalKarate.nex` in the NextZXOS Browser. The first run downloads the original disk image through the Next's WiFi and saves it as `International Karate.dsk`, beside the NEX. Later runs need no network. You can also put the file there yourself. It must be 194816 bytes with CRC32 `7321DCB7`. The program checks it at each start, and never writes over a file that is on the card.

The original has two parts. Press 1 for Egypt and Japan, or 2 for Sydney, Rio and New York. To change the part, start the program again.

## Play

A key ends the tune on the title. Then press 1 for one player or 2 for two players, and G to start. G alone starts a demo. Key 7 leaves a game.

Each player has eight directions and a button:

| | Player 1 | Player 2 |
|---|---|---|
| up left, up, up right | Q, W, E | I, O, P |
| left, right | A, D | J, L |
| down left, down, down right | Z, X, C | N, M, SYMBOL SHIFT |
| button | S | K |

A Kempston joystick works at the same time as the keys. It is player 1 in a game for one, and player 2 in a game for two.

For a fighter who looks to the right:

| | Alone | With the button |
|---|---|---|
| up | jump | flying kick |
| up right | punch | somersault forward |
| right | walk forward | kick |
| down right | high kick | low kick |
| down | kick from the ground | turn, low punch |
| down left | low punch | turn, kick |
| left | walk back | roundhouse kick |
| up left | turn, punch | somersault back |

A clean hit is a full point, a poor one half a point. Two points win a round, and two rounds win the bout. After a bout that you win comes an extra scene: jump over the things that fly at you, or break the boards with a flying kick. Then you fly to the next city.

## Build

You need git, GNU make, Python 3.9 or later, and Docker with `z88dk/z88dk:latest`.

```
git submodule update --init
make            build/debug/InternationalKarate.nex
make release    build/release/InternationalKarate.nex
```

The build does not need the disk image. The tools that make the pictures do, in `original/`, and they need Pillow.

`game.cfg` has the settings of the start-up. [docs/map.md](docs/map.md) describes the original, and [AGENTS.md](AGENTS.md) this program.

## Licence

The framework in the program, Git Init to Games Hit, is Copyright (c) 2026 Xalior/Stale Pixels, under the [MIT licence](https://github.com/StalePixels/gitinit2gameshit/blob/main/LICENSE).
