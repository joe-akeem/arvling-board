# 5. Check the voltage before the readers get 5 V

Up to now the reader was powered from the 3.3 V pin. That's not enough for five readers, so in the board they get 5 V. But the data lines SDA and SCL must never carry more than 3.3 V at the Pi, or it gets damaged. A reader has its own 3.3 V regulator; on ours SDA and SCL were only at 2.6 V even with 5 V. Readers from other makers look the same but can be built differently. So measure once:

1. Switch the Pi off (`sudo poweroff`) and unplug it. Pull all wires off the Pi.
2. Connect only two wires to the 4-pin header of one reader: **VCC to pin 4 (5 V)**, front, 2nd from the right, and GND to pin 6. SDA and SCL stay unconnected.
3. Plug in the power. The red LED on the reader lights up.
4. Set the multimeter to DC voltage (V⎓, 20 V range), black probe on GND of the reader, red probe on VCC, SDA and SCL in turn.

| Measuring point | Expected | Ours |
| --- | --- | --- |
| VCC | about 5 V (4.8–5.3 V) | 5.17 V |
| SDA | 3.3 V at most | 2.58 V |
| SCL | 3.3 V at most | 2.58 V |

!!! warning
    If SDA or SCL show more than 3.3 V, say 5 V, the readers must not go into the board like this. They then need their own 3.3 V regulator (for example a small AMS1117-3.3 board); we don't describe that here. If you have several readers from the same pack, measuring one is enough.
