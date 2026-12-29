# Raspberry Pi

The brain of the board is a Raspberry Pi 3 Model B (later possibly a Pi Zero 2 W). This folder has the SD card image, the services that run on it and a test for the NFC readers. Test every part on its own at the Pi before you build it into the rune circle. Pins and wiring in the finished board: rune circle, «Wiring» (moving to this repository soon).

| File | Contents |
| --- | --- |
| `image/` | Builds the SD card image with pi-gen, see [image/README.md](image/README.md) |
| `arvling-box.service` | systemd service of the board (`python -m arvling_box`) |
| `arvling-einrichtung.service` | systemd service for the Wi-Fi setup over a hotspot (runs as root) |
| `arvling-box.env` | template for `/etc/arvling-box.env` (server, box ID, code, language) |
| `reader_test.py` | test for the NFC readers, on the image as `reader-test` |

## Set up the Pi

1. Write the image `arvling-box-<date>.img.xz` to the microSD card with the [Raspberry Pi Imager](https://www.raspberrypi.com/software/) («Use custom»), without custom settings.
2. Switch on. Without a known Wi-Fi, the Pi opens the open hotspot `Arvling-Runenkreis` after about a minute. Connect a phone to it; the setup page opens by itself (otherwise go to `http://10.42.0.1`). Enter Wi-Fi, password and country. Under «Für Bastler» set a password for the user `pi` (only possible once; afterwards change it with `passwd`).
3. After about a minute: `ssh pi@arvling-box.local`.

The image has I2C switched on, `i2c-tools`, the reader libraries, the board service and the reader test. SSH is on, but there is no default password.

## One reader directly at the Pi

For the first test the reader is powered from the Pi's **3.3 V pin**, not 5 V. Then SDA and SCL stay at 3.3 V at most, and you need neither a multimeter nor the multiplexer. One reader works with the current of the 3.3 V pin, five don't.

1. Solder the 4-pin header (GND, VCC, SDA, SCL), inserted from the side with the black chip. On the other side the same holes are labelled GND, VCC, TXD, RXD (TXD = SDA, RXD = SCL). For the power chain, solder only VCC and GND of the 8-pin header, inserted the same way, the pins pointing inwards over the board.
   Without power, check with a multimeter (continuity or 200 Ω): VCC–VCC and GND–GND between the headers are connected, VCC–GND is not close to 0 Ω. The power LED glows faintly while you measure, because the test current flows through it; that's harmless.
2. Set the small switch next to the HSU/I2C/SPI table to I2C: lever 1 ON, lever 2 off. Peel off the protective film over the levers first.
3. With the Pi switched off, connect:

   | Reader | Pi |
   | --- | --- |
   | VCC | pin 1 (3.3 V) |
   | GND | pin 6 (GND) |
   | SDA | pin 3 (GPIO 2) |
   | SCL | pin 5 (GPIO 3) |

4. Switch on. `i2cdetect -y 1` shows the reader at `24`. If it's missing: check the switch, the solder joints and whether SDA/SCL are swapped.
5. Start the test:

   ```sh
   reader-test
   ```

   Put a figure's sticker or the card that came with the reader on it. The test shows the UID (`04:A2:3F:…`) and how long reading took, and «removed» when you take it away. The UID must be the same as the one a phone shows for this chip.
6. Test every reader like this, one at a time (number them with tape). To switch readers, always: stop the test with Ctrl+C, `sudo poweroff`, wait until the green LED stops blinking, unplug, move the cable to the next reader, plug in again.

If reading stops with timeouts or «read error», the Pi doesn't cope well with the PN532's clock stretching. Add `dtparam=i2c_arm_baudrate=50000` to `/boot/firmware/config.txt` and reboot.

## Several readers through the multiplexer

Only once one reader works directly. Solder the multiplexer (TCA9548A): insert the two straight 12-pin headers from the component side, pins up, solder underneath; first one pin at each end, align, then the rest. Check for bridges with a magnifier; VIN to GND must not be close to 0 Ω. Leave A0–A2 and RST open (address `70`).

Before connecting the readers to the multiplexer, measure once: one reader alone on pin 4 (5 V) and pin 6, SDA and SCL unconnected. VCC about 5 V, SDA and SCL at most 3.3 V (we measured 5.17 V, 2.58 V, 2.58 V). `i2cdetect -y 1` then shows only the multiplexer at `70`. One reader on channel 0 first, then all of them:

```sh
reader-test --channels 0
reader-test --channels 0,1,2,3,4
```

The test reads the readers in turn, each waits 0.2 s for a chip (`--wait`). With 5 readers one round takes up to 1 s.

## Board service

The service `arvling-box` (set up in the image) starts at power-on (`python -m arvling_box`). So far it does the **start-up announcement** (`src/arvling_box/start.py`): it checks the readers, then network, game server and pairing, and then says, after a chime, «Der Runenkreis ist erwacht. Stellt eure Arvlinge auf!» («The rune circle is awake. Put your Arvlings on the board!»). If something is missing, it says what:

- no Wi-Fi (only 60 s after start, Wi-Fi sometimes takes that long; if the setup hotspot is already running, right away and with its name)
- arvling.com can't be reached
- the board isn't paired with an account
- a reader is missing (which field)

«No Wi-Fi» and «server unreachable» are said at most three times, 2 minutes apart; the board keeps checking quietly and says «awake» as soon as everything works. The sentences are files on the board (`announcements/`), so announcements work without network too. Without a box ID in `/etc/arvling-box.env` the board counts as not paired (enter it on the setup page or by hand, then `sudo systemctl restart arvling-box`).

Texts are in `announcements/texts.json`. The recordings are made with the board's voice outside this repository; if a file is missing, `espeak-ng` reads the text.

New announcements or changed code reach the board with a new image. To try something without a new image:

```sh
# on your computer, in this repository
rsync -a --relative src/arvling_box announcements pi@arvling-box.local:arvling/

# on the Pi
sudo cp -r ~/arvling/src ~/arvling/announcements /opt/arvling/
sudo chown -R arvling: /opt/arvling && sudo systemctl restart arvling-box
journalctl -u arvling-box -f
```

Sound is played with `aplay` on the default device. From the first image after `v2026.12.28` on, that is the amplifier (MAX98357A on I2S, see [What's in it](image/README.md#whats-in-it)); the volume is the mixer control `Master` (`amixer sset Master 80%`). The language of the announcements is set in `ARVLING_SPRACHE` (`de` or `en`), not on arvling.com: at start-up the server may not be reachable yet.
