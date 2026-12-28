# 3. Connect the reader

Switch the Pi off (`sudo poweroff`) and unplug it. For this test the reader is powered from the Pi's 3.3 V pin. That keeps the data lines safely at 3.3 V too, and you don't have to measure any voltage yet. The 3.3 V pin can power one reader; for all five it won't be enough later.

How to find the pins: USB sockets on the left, the long pin header at the front. Pin 1 is at the back on the far right; underneath it, on the bottom side, there's a square solder pad. At the back, pins 3, 5, 7 … follow to the left; at the front are pins 2, 4, 6 …

```text
  USB      back:   …  [5] SCL  [3] SDA  [1] VCC
  left     front:  …  [6] GND  [4]      [2]
```

| Reader | Pi | Where |
| --- | --- | --- |
| VCC | pin 1 (3.3 V) | back, far right |
| SDA | pin 3 (GPIO 2) | back, 2nd from the right |
| SCL | pin 5 (GPIO 3) | back, 3rd from the right |
| GND | pin 6 | front, 3rd from the right |

!!! danger "Careful"
    Pins 2 and 4 at the front right carry 5 V; nothing goes there.

After switching on, a red LED lights up on the reader.

<figure markdown>
  ![Raspberry Pi 3 in its case with the USB sockets on the left; four coloured wires at the right end of the front pin header lead to the 4-pin header of the red reader, whose red LED is on. Top right an Arvling turned upside down, under its base the NFC sticker with its antenna](../images/build/reader-wired.webp){ width="720" }
  <figcaption>Wired up: USB sockets on the left, the four wires at the right end of the pin header. The red LED on the reader is on. Next to it an Arvling with the NFC sticker under its base.</figcaption>
</figure>
