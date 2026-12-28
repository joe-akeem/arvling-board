# Shopping list

Only what you need up to the last step in this guide; the list grows with it. So far: five readers connected to the Pi through the multiplexer.

| Part | Quantity | Where |
| --- | --- | --- |
| Raspberry Pi 3 Model B with power supply (5.1 V, 2.5 A, Micro-USB) and microSD card (16–32 GB) | 1 | – |
| NFC reader PN532 V3 (red board, 42 × 40 mm), pack of 2 readers with pin headers and female–female jumper wires (4 per reader, enough for these steps) | 3 packs (5 readers and 1 spare) | [Amazon](https://www.amazon.de/dp/B0FHDNV21X) |
| NFC stickers NTAG215, Ø 23 mm, roll of 50 (one per Arvling) | 1 roll | [Amazon](https://www.amazon.de/dp/B0GD58F3RB) |
| I2C multiplexer TCA9548A (or PCA9548A), 8 channels, small board (ours is black, there are purple and blue ones too), pack of 5 with pin headers | 1 pack (1 multiplexer and 4 spares) | [Amazon](https://www.amazon.de/dp/B0HH8BYWXR) |
| Soldering iron and solder | – | – |
| Multimeter with continuity tester | 1 | – |

The links show what we bought; any equivalent part will do. We don't earn anything from them.

## Which chips?

NFC stickers of type **NTAG213 or NTAG215** (NFC-A, ISO 14443A). The reader knows them, and Android phones read them too. Chips following ISO 15693, like the ones in some audio-player figures, are not recognised by the reader. MIFARE Classic, like the card and key fob that come with the readers, can be read, but for your Arvlinge NTAG stickers are the better choice.
