# Arvling Board

> **🚧 Under construction.** We are moving the build files out of a private repository right now. Expect missing parts, broken links and changes without notice. Nothing here is ready to build yet.

Arvling is a tabletop role-playing game for families with an AI game master, the *skald*. You place your figures, the *Arvlinge*, on the fields of a 3D-printed castle ruin. The board recognises them by the NFC chip in their base and the skald tells the story from inside the ruin. No screen at the table: just you, your figures and a die.

This repository has everything you need to build the board yourself, and the software that runs on it:

| Folder | Contents | Status |
| --- | --- | --- |
| [`pi/`](pi/) | Raspberry Pi: SD card image (built with pi-gen), services, reader test | moved, [images released](https://github.com/joe-akeem/arvling-board/releases) by GitHub Actions from a tag |
| [`src/arvling_box/`](src/arvling_box/) | Board software: start-up announcements, pairing, Wi-Fi setup over a hotspot; later the game client | moved |
| [`announcements/`](announcements/) | What the board says by itself, as text and recordings (German, English) | moved |
| [`figures/`](figures/) | Printable figures and the script that adds base and sticker recess | moved |
| `castle-ruin/` | The castle ruin: generator script, STL files for printing, wiring | planned, licence of the source model to be clarified |
| `protocol/` | The protocol between board and game server: JSON Schema, examples, Python and npm packages ([description](docs/protocol.md)) | version 1 |
| [`docs/`](docs/) | Build guide, published as a website: [joe-akeem.github.io/arvling-board](https://joe-akeem.github.io/arvling-board/) | Raspberry Pi and readers so far |

Code and file names moved over from the original project are still partly German; they will be translated.

To preview the build guide locally: `uvx --with mkdocs-material mkdocs serve`, then open http://127.0.0.1:8000.

The game server that runs the AI is not part of this repository. The board connects to it over the internet.

## Why open?

You put this board on your kitchen table, with a microphone in it. You should be able to read exactly what it does. And if you have a 3D printer and a soldering iron, you should be able to build one.

## Licences

- Software (everything in `src/`, `pi/`, `protocol/` and the scripts): [Apache License 2.0](LICENSE)
- 3D models, images and the build guide: [CC BY-NC-SA 4.0](LICENSE-models.md). Build and remix them, but don't sell them.
- The name «Arvling», the logo and the characters are not covered by these licences, see [TRADEMARKS.md](TRADEMARKS.md).
