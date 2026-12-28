# Map of the original

International Karate for the Spectrum, as the disk image `International Karate.dsk` has it. `tools/map/map.json` lists every item of the file with its place. `tools/map/check.py` decodes them all and names the bytes that are in no item. `tools/map/items.py` writes the list.

Addresses are those of the running game. Numbers of moves and frames are hexadecimal, as in the code.

## The disk

40 tracks of 9 sectors with 512 bytes. The ids go from 0xC1 to 0xC9, in turns, so a file has a piece for each sector. The directory is in the first 4 sectors, and a block has 1024 bytes.

| File | What |
|---|---|
| `DISK` | a BASIC program that asks for part 1 or part 2 and loads `IK1` or `IK2` |
| `IK1`, `IK2` | BASIC loaders: the loading screen, one part of the game, two seconds, `RANDOMIZE USR 27584` |
| `IKS` | the loading screen, 6912 bytes, plain |
| `IKC1`, `IKC2` | the two parts of the game, 40000 bytes each, loaded to 0x61C6 and plain |

Each file has a header of 128 bytes. The other names in the directory are a text for the catalogue.

The game starts at 0x6BC0. Both parts have the same code and the same tables, and other rooms. In part 2, everything from 0x6F2A to 0x7908 is 6 bytes later than in part 1. The addresses here are those of part 1.

## Rooms

The table at 0x6F22 has the packed pictures of the rooms.

| Part | Rooms |
|---|---|
| 1 | 0xDB42 Egypt, 0xE9C8 Japan |
| 2 | 0xDB42 Sydney, 0xF2B9 Rio, 0xE615 New York |

A packed picture is two blocks, 4096 bytes of pixels for the top two thirds in the order of the screen, then 512 colours for 16 rows. A byte below 0x80 is a count, and the next byte repeats that many times. A byte from 0x81 is 0x80 plus a count of plain bytes. A 0 ends a block. The floor has no pixels and one colour.

The judge is 19 cells at 0xA301: one in row 12 at column 28, three in row 13 at column 27, then three rows of five at column 26. He replaces the pixels of the room.

## Fighters

The table at 0x6547 has an offset for each frame, and the address is that offset plus 0xAB01. A frame starts with a byte: bits 5 to 7 plus 4 is the width in bytes, bits 0 to 4 plus 17 is the height. The pixels follow, from the top, with no mask. A set bit is black, and nothing else hides what is behind.

The feet of a frame are at the bottom of a box of 48 lines. The place of a fighter is the left side of the frame for one who looks right. For one who looks left, the picture is mirrored in a box of 96 pixels that starts 48 to the left of the place. x counts in pixels, and only its multiples of 8 show. y counts up from the bottom of the screen, 0x27 on the ground.

**Fault:** frame 24 has no picture. Its offset is 0, so frame 0 shows for one pass in the somersault to the back.

## Moves

The scripts are at 0x6419, 16 bytes for each move: byte 0 is not used, then frames, and 0xFF ends. A script shows one frame in each pass. At its end the fighter keeps the last frame, and the next pass starts the move that he wants then.

| Move | | Move | |
|---|---|---|---|
| 01 | jump | 0A | somersault to the right |
| 02 | punch | 0B | kick |
| 03 | walks right | 0C | low kick |
| 04 | high kick | 0D | turns, low punch |
| 05 | kick from the ground | 0E | turns, kick |
| 06 | low punch | 0F | roundhouse kick |
| 07 | walks left | 10 | somersault to the left |
| 08 | turns, punch | 11 | low punch, for player 2 |
| 09 | flying kick | 12 | bow |

A fighter who walks back starts at byte 6 of the row, after his first frame. **Fault:** the game looks at the first fighter that walks only, so when both walk, fighter 1 always has the script for forward.

- Walk: 8 pixels in the pass after the first frame.
- Jump 0x6632, somersaults 0x6610 and 0x6620: a pair of x and y for each picture, added after it is shown.
- Flying kick 0x775F: the same, added before the picture, and x goes the way that he looks.
- After each picture x stays from 0x18 to 0xB6.
- Frame 17 turns the fighter round, but not in move 0F. **Fault:** when both turn in one pass, only fighter 0 does.

## Controls

A direction is 1 for up and goes on with the clock to 8. The button adds 8.

| | Up, and round with the clock | Button |
|---|---|---|
| Player 1 | W E D C X Z A Q | S |
| Player 2 | O P L SYMBOL SHIFT M N J I | K |

Down and the button are move 0D for player 1. For player 2 they are 0D when one of the two keys was down in the last pass, and 11 when both are new.

The moves are for a fighter who looks right. The table at 0x75E7 has 10 moves, and the 10 after them are those for one who looks left.

The Kempston joystick is player 1 with one player, when it is not at rest, and player 2 with two. The game looks for it once, at the start: the port must read 0.

**Faults:** the option for a Sinclair joystick reads the keys and does not use them. While the joystick is not at rest in a game for one player, the computer can repeat its last wish. Key 7 leaves a game.

## A pass

1. The keys, then the computer.
2. The way of a walk. The turned moves for a fighter who looks left. The way of a flying kick.
3. The next frame of both scripts, and the picture.
4. The way of a jump, and the sides.
5. The hits of fighter 0, then of fighter 1.
6. Who has two full points wins the round. Who has two rounds wins the bout.
7. The clock, then the turns, then key 7.

Nothing paces a pass. It takes as long as its picture, 157 ms on average. In T-states:

| | |
|---|---|
| each pass | 363700 |
| each fighter | 350 for each byte of his frame that is not 0 |
| when he looks right | 168 more for each line |
| when he looks left | 60500 more, and 15900 for each 8 pixels that x is below 48 |

Code and waits below 0x8000 are in the memory that the display slows down.

## Hits

Nine frames hit: the list is at 0x6AE0. The rows are at 0x6AEA, 10 bytes each, the row of the last frame first. A row has 6 frames of the other fighter, two distances, and his fall as a move and a step. The rows for a fighter who is hit from behind are 0x50 bytes further on.

The one who hits must look at the other one. The distance is that of both places, without its low 3 bits, and must be one of the two. A distance with bit 3 set is half a point, and the other one a full point.

All stands still for 231 ms after a full point, and 8 ms after a half. Then three pictures show the fall. The one who fell goes 8 to the right when he is fighter 1, and 16 to the left when he is fighter 0, after the first two. Then noise, and a wait.

## Points

The points of a fighter are one byte: bits 0 to 2 are half points, bit 3 and up the rounds, bits 6 and 7 the bouts. A sum of 4 or more becomes 6, and 6 wins the round. The lamps show the three low bits.

- A hit is worth 100 for each count in the tables at 0x74E8, plus 100.
- A round is worth (8 × tens + 7 + ones of the clock) with bit 0 set, times 100. **Fault:** the text says 100 for each second.
- **Fault:** the loser of a round loses his rounds as well.
- **Fault:** a digit that comes to 9 or more becomes 0 and counts 1 for the next. The scores have no 9.
- The clock starts at 30 and takes 14 passes for each count.
- When the time is up, the judge says who has more points. **Fault:** the other fighter gets the round.
- After three rounds, one of three blocks is gone. After three blocks the game is over.
- **Fault:** bits 6 and 7 are in the comparison of who leads. After a bout that is won, the other fighter needs more than rounds to win one.

A bout that the player wins leads to an extra scene, the flight, and the next room. A win in the last room, after all rooms were done once, ends the game with a text. When the computer wins the bout, the title comes back at once.

The better score of the last game can have a name in the table, but not the computer's. **Faults:** the rows below do not move down, and only the first four digits say who was better.

## Extra scenes

They come in turns. Fighter 1 is in the picture for each player.

**Things that fly.** Seven are at 0x72AC: a place on the screen, the way, and the shape. Six come, from the last to the second. Each goes 16 pixels in a pass, 12 times. It hits when the two bytes under its top line add up to a number that is not 0. A thing that is over is worth 500. **Fault:** the 500 stay with the fighter, and count again each time that the scores show, until his next hit.

**Boards.** The fighter can walk and do one flying kick. A start from 0x68 to 0x8F breaks boards: ((x / 8) AND 3) OR 1 of three parts. **Fault:** the price is on the screen and not in the score.

## The computer

It looks at the distance, and asks for a move in each pass.

| Looks at the other one | Distance | |
|---|---|---|
| yes | 0x38 and up | walks nearer |
| yes | 0x20 to 0x37 | a random move of a row of 8 |
| yes | below 0x20 | another row |
| no | 0x20 and up | turns |
| no | below 0x20 | a third row |

The rows are at 0x6788, three for each side. When the other one does a move that is not in the list at 0x67B8, the row is that list half of the time. It has two moves and rests.

A random number is the low three bits of the next byte of the ROM, from 0x0000 to 0x1FFF.

## Sounds

The speaker is bit 4 of port 0xFE, and the CPU runs each sound to its end.

| Sound | |
|---|---|
| tune | two voices at 0xA8D1 and 0xA9B3, a byte for each note. At 0x40 a voice starts again at the address that the state has at 0xA71E or 0xA722 |
| voices | 7 words from 0xCA6B on, one bit for each 426 T-states, the highest first |
| noise | 11 × 256 steps of 90 to 97 T-states. A pattern of 8 bits turns, and a step with a set bit gives the speaker the next bit of the ROM from 0x03E8 on |

A note is 443000 T-states, 126 ms. 12 plus the note is the place in the table at 0xA7D5, which has half a wave in steps of 96 T-states. A half wave of 1 is a rest. In the first voice, a sum from 0x80 is a drum, and the second voice is then the pattern of its noise:

| Sum | |
|---|---|
| 0xFF | one noise, 402000 T-states |
| 0xC0 | 19 waves, each longer than the last |
| other | four quarters. The low four bits say which have noise |

The tune plays on the title until a key is down, and 27 notes of it after a bout and for the flight. There the second voice starts again and the first goes on.

## Texts

The font is the ROM's. The lengths are fixed.

| Address | |
|---|---|
| 0x6EE6 | the panel |
| 0x6F00 | the bonus. The digits of the clock go to bytes 9, 10, 18 and 19 |
| 0x705F | the words of the judge, 5 each |
| 0x708C | the prices, 7 each |
| 0x718E | who wins, 32 each |
| 0x74A3 | the end, 6 |
| 0x7889 | the price of the boards, 5 each |
| 0xD546 | the banner, 15 columns of 3, the last column first. Bytes 17, 14, 11 and so on get the name of the room |
| 0xD581 | the table: a head of 15, 5 rows of 14 with a colour first, and a notice of 128 |
| 0xD765 | the options, 6 lines of 10 |
| 0xD953 | the names of the rooms, 6 each |

## Not used

`check.py` lists what is in no item. 0x9300 has what the loader of a tape left, and 0x8000 a room: both are written over at the start. 0x74AF, 0xCA2C and 0xDA11 in part 1 are old code. In part 2, 0xDA11 is a text that nothing shows. 0xAA94 and 0xF69C are pieces of packed pictures. The empty sectors and blocks of the disk have the bytes of other files.
