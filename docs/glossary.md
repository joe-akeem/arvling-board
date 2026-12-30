# Glossary

Fixed English terms for this repository. The game itself is German first; the German term is given where code, file names or the board's announcements still use it.

| Term | German | Meaning |
| --- | --- | --- |
| **Arvling** (plural **Arvlinge**) | Arvling, Arvlinge | any figure of the game, printed, bought or only online |
| **skald** | Skalde, Skaldin | the AI game master. On the board it is a figure of its own (Adventure, Romance, Explicit) on one of the fields; without a skald no adventure starts. In code also `spielleiter` |
| **game board** | Spielbrett | the rune circle with its fields and the readers underneath. Never just «board» in user-facing text if it could be confused with a circuit board |
| **rune circle** | Runenkreis | the 3D-printed board: a campfire with five fields around it and rune stones along the edge; the electronics sit inside |
| **board** (in code and services) | Box | the device: Raspberry Pi with readers, amplifier, speaker, microphone. Services and hostname say `arvling-box` |
| **field** | Feld | a place for a figure, with a reader underneath; 5 fields, field 1 is meant for the skald (but every field accepts every figure). In the protocol `slot` |
| **enemy marker** | Gegnermarke | one of 8 numbered tokens on the table beside the game board; in a fight the skald says which enemy goes on which marker. Cardboard drawings go into its slots, or it lies number up |
| **reader** | Leser | PN532 NFC reader under a field |
| **multiplexer** | Verteiler | I2C multiplexer TCA9548A; every reader has its own channel because all PN532 share one address |
| **age group** | Altersstufe | Knöpfe (4–6), Abenteurer (7–10), Helden (11–15), Veteranen (16+); the German names are used as they are |
| **level** | Level | progress of a figure; never call it «stage» |
| **species** | Spezies | elf, dwarf, human …; never «race». In code `spezies` |
| **box ID** | Box-ID | identifies a board; created when pairing |
| **pairing code** | Kurzcode | six digits the board announces and you enter on arvling.com to pair it (planned) |
| **device token** | Gerätetoken | the key a paired board uses to log in to the game server |
| **game server** | Spielserver | runs the AI; not part of this repository |
| **announcement** | Ansage | a fixed sentence the board says by itself, e.g. at start-up (`announcements/`) |
| **setup page** | Einrichtungsseite | the page on the board's hotspot `Arvling-Runenkreis` for Wi-Fi, country, box ID and the `pi` password |
